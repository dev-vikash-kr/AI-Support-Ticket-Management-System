from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()


class UserRegistrationTests(APITestCase):

    def test_customer_registration_success(self):

        data = {
            "username": "test_customer",
            "email": "customer@example.com",
            "password": "SecurePass@9876",
            "confirm_password": "SecurePass@9876"
        }

        response = self.client.post(
            "/api/accounts/register/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        user = User.objects.get(username="test_customer")

        self.assertEqual(user.role, User.Role.CUSTOMER)

        self.assertTrue(
            user.check_password("SecurePass@9876")
        )

        self.assertNotEqual(user.password, data["password"])


    def test_registration_password_mismatch(self):

        data = {
            "username": "invalid_customer",
            "email": "invalid@example.com",
            "password": "SecurePass@9876",
            "confirm_password": "DifferentPass@123"
        }

        response = self.client.post(
            "/api/accounts/register/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertFalse(
            User.objects.filter(
                username="invalid_customer"
            ).exists()
        )
    def test_duplicate_email_registration(self):

        User.objects.create_user(
            username="existing_customer",
            email="customer@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        data = {
            "username": "new_customer",
            "email": "CUSTOMER@example.com",
            "password": "SecurePass@9876",
            "confirm_password": "SecurePass@9876"
        }

        response = self.client.post(
            "/api/accounts/register/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertIn("email", response.data)

        self.assertFalse(
            User.objects.filter(
                username="new_customer"
            ).exists()
        )

# JWT Login Tests

class UserLoginTests(APITestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="login_customer",
            email="login@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

    def test_login_success(self):

        data = {
            "username": "login_customer",
            "password": "SecurePass@9876"
        }

        response = self.client.post(
            "/api/accounts/login/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn("access", response.data)

        self.assertIn("refresh", response.data)

    def test_login_invalid_password(self):

        data = {
            "username": "login_customer",
            "password": "WrongPassword@123"
        }

        response = self.client.post(
            "/api/accounts/login/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        self.assertNotIn("access", response.data)

        self.assertNotIn("refresh", response.data)

    def test_refresh_token_success(self):

        login_response = self.client.post(
            "/api/accounts/login/",
            {
                "username": "login_customer",
                "password": "SecurePass@9876"
            },
            format="json"
        )

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK
        )

        refresh_token = login_response.data["refresh"]

        response = self.client.post(
            "/api/accounts/token/refresh/",
            {"refresh": refresh_token},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn("access", response.data)

    def test_authenticated_profile_access(self):

        login_response = self.client.post(
            "/api/accounts/login/",
            {
                "username": "login_customer",
                "password": "SecurePass@9876"
            },
            format="json"
        )

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK
        )

        access_token = login_response.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}"
        )

        response = self.client.get(
            "/api/accounts/profile/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data["username"],
            self.user.username
        )


    def test_unauthenticated_profile_access(self):

        response = self.client.get(
            "/api/accounts/profile/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_logout_blacklists_refresh_token(self):

        login_response = self.client.post(
            "/api/accounts/login/",
            {
                "username": "login_customer",
                "password": "SecurePass@9876"
            },
            format="json"
        )

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK
        )

        access_token = login_response.data["access"]
        refresh_token = login_response.data["refresh"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}"
        )

        logout_response = self.client.post(
            "/api/accounts/logout/",
            {"refresh": refresh_token},
            format="json"
        )

        self.assertEqual(
            logout_response.status_code,
            status.HTTP_205_RESET_CONTENT
        )

        # Remove the authorization header
        self.client.credentials()

        # Attempt to reuse the blacklisted refresh token
        refresh_response = self.client.post(
            "/api/accounts/token/refresh/",
            {"refresh": refresh_token},
            format="json"
        )

        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        self.assertNotIn("access", refresh_response.data)

    def test_logout_with_another_users_token(self):

        from rest_framework_simplejwt.tokens import RefreshToken

        another_user = User.objects.create_user(
            username="another_customer",
            email="another@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        own_refresh = RefreshToken.for_user(self.user)

        another_refresh = RefreshToken.for_user(another_user)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {own_refresh.access_token}"
        )

        response = self.client.post(
            "/api/accounts/logout/",
            {"refresh": str(another_refresh)},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        # Verify the other user's refresh token still works
        self.client.credentials()

        refresh_response = self.client.post(
            "/api/accounts/token/refresh/",
            {"refresh": str(another_refresh)},
            format="json"
        )

        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_200_OK
        )

# Admin Account Permission Tests

class AdminAccountTests(APITestCase):

    def setUp(self):

        self.admin = User.objects.create_user(
            username="test_admin",
            email="admin@example.com",
            password="SecurePass@9876",
            role=User.Role.ADMIN,
            is_staff=True
        )

    def test_admin_can_create_support_user(self):

        self.client.force_authenticate(user=self.admin)

        data = {
            "username": "new_support",
            "email": "support@example.com",
            "password": "SecurePass@9876"
        }

        response = self.client.post(
            "/api/accounts/create-support/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        support_user = User.objects.get(
            username="new_support"
        )

        self.assertEqual(
            support_user.role,
            User.Role.SUPPORT
        )

        self.assertTrue(
            support_user.check_password("SecurePass@9876")
        )


    def test_customer_cannot_create_support_user(self):

        customer = User.objects.create_user(
            username="test_customer",
            email="customer@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        self.client.force_authenticate(user=customer)

        data = {
            "username": "unauthorized_support",
            "email": "support@example.com",
            "password": "SecurePass@9876"
        }

        response = self.client.post(
            "/api/accounts/create-support/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.assertFalse(
            User.objects.filter(
                username="unauthorized_support"
            ).exists()
        )

    def test_support_cannot_create_support_user(self):

        support = User.objects.create_user(
            username="test_support",
            email="support@example.com",
            password="SecurePass@9876",
            role=User.Role.SUPPORT
        )

        self.client.force_authenticate(user=support)

        data = {
            "username": "new_support",
            "email": "new_support@example.com",
            "password": "SecurePass@9876"
        }

        response = self.client.post(
            "/api/accounts/create-support/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.assertFalse(
            User.objects.filter(
                username="new_support"
            ).exists()
        )

    def test_admin_can_view_customer_list(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/accounts/customers/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_admin_can_view_support_list(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/accounts/support-users/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_non_admin_cannot_view_user_lists(self):

        for role in [User.Role.CUSTOMER, User.Role.SUPPORT]:

            user = User.objects.create_user(
                username=f"test_{role}",
                email=f"{role}@example.com",
                password="SecurePass@9876",
                role=role
            )

            self.client.force_authenticate(user=user)

            urls = [
                "/api/accounts/customers/",
                "/api/accounts/support-users/"
            ]

            for url in urls:

                with self.subTest(role=role, url=url):

                    response = self.client.get(url)

                    self.assertEqual(
                        response.status_code,
                        status.HTTP_403_FORBIDDEN
                    )