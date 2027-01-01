from django.contrib.auth import get_user_model
from django.test import override_settings

from rest_framework.test import APITestCase
from rest_framework import status

from .models import Ticket, TicketComment

User = get_user_model()


@override_settings(AI_AUTO_ANALYSIS_ENABLED=False)
class TicketCreationTests(APITestCase):

    def setUp(self):

        self.customer = User.objects.create_user(
            username="ticket_customer",
            email="customer@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

    def test_customer_can_create_ticket(self):

        self.client.force_authenticate(user=self.customer)

        data = {
            "title": "Damaged Product",
            "description": "I received a damaged mattress.",
            "priority": "HIGH"
        }

        response = self.client.post(
            "/api/tickets/create/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        ticket = Ticket.objects.get(id=response.data["id"])

        self.assertEqual(ticket.title, data["title"])

        self.assertEqual(ticket.customer, self.customer)

        self.assertEqual(ticket.status, "OPEN")

        self.assertEqual(ticket.priority, "HIGH")

        self.assertIsNone(ticket.assigned_to)

    def test_non_customer_cannot_create_ticket(self):

        for role in [User.Role.SUPPORT, User.Role.ADMIN]:

            user = User.objects.create_user(
                username=f"test_{role}",
                email=f"{role}@example.com",
                password="SecurePass@9876",
                role=role
            )

            self.client.force_authenticate(user=user)

            data = {
                "title": "Unauthorized Ticket",
                "description": "Testing ticket permissions.",
                "priority": "HIGH"
            }

            with self.subTest(role=role):

                response = self.client.post(
                    "/api/tickets/create/",
                    data,
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

                self.assertFalse(
                    Ticket.objects.filter(
                        title="Unauthorized Ticket"
                    ).exists()
                )

    def test_unauthenticated_user_cannot_create_ticket(self):

        data = {
            "title": "Anonymous Ticket",
            "description": "Testing unauthenticated access.",
            "priority": "MEDIUM"
        }

        response = self.client.post(
            "/api/tickets/create/",
            data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        self.assertFalse(
            Ticket.objects.exists()
        )

# Ticket Access Permission Tests

class TicketAccessTests(APITestCase):

    def setUp(self):

        self.customer1 = User.objects.create_user(
            username="customer1",
            email="customer1@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        self.customer2 = User.objects.create_user(
            username="customer2",
            email="customer2@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        self.ticket1 = Ticket.objects.create(
            title="Damaged Product",
            description="Received a damaged product.",
            customer=self.customer1,
            status="OPEN",
            priority="HIGH"
        )

        self.ticket2 = Ticket.objects.create(
            title="Payment Issue",
            description="Payment deducted twice.",
            customer=self.customer2,
            status="OPEN",
            priority="MEDIUM"
        )

    def test_customer_can_view_only_own_tickets(self):

        self.client.force_authenticate(
            user=self.customer1
        )

        response = self.client.get(
            "/api/tickets/list/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        ticket_ids = [
            ticket["id"] for ticket in response.data
        ]

        self.assertEqual(
            ticket_ids,
            [self.ticket1.id]
        )


    def test_support_can_view_only_assigned_tickets(self):

        support = User.objects.create_user(
            username="test_support",
            email="support@example.com",
            password="SecurePass@9876",
            role=User.Role.SUPPORT
        )

        self.ticket1.assigned_to = support
        self.ticket1.save()

        self.client.force_authenticate(user=support)

        response = self.client.get(
            "/api/tickets/list/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        ticket_ids = [
            ticket["id"] for ticket in response.data
        ]

        self.assertEqual(
            ticket_ids,
            [self.ticket1.id]
        )

    def test_admin_can_view_all_tickets(self):

        admin = User.objects.create_user(
            username="test_admin",
            email="admin@example.com",
            password="SecurePass@9876",
            role=User.Role.ADMIN,
            is_staff=True
        )

        self.client.force_authenticate(user=admin)

        response = self.client.get(
            "/api/tickets/list/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        ticket_ids = [
            ticket["id"] for ticket in response.data
        ]

        self.assertCountEqual(
            ticket_ids,
            [self.ticket1.id, self.ticket2.id]
        )

    def test_customer_can_view_own_ticket_detail(self):

        self.client.force_authenticate(
            user=self.customer1
        )

        response = self.client.get(
            f"/api/tickets/{self.ticket1.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data["id"],
            self.ticket1.id
        )

    def test_customer_cannot_view_another_ticket_detail(self):

        self.client.force_authenticate(
            user=self.customer1
        )

        response = self.client.get(
            f"/api/tickets/{self.ticket2.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_support_ticket_detail_permissions(self):

        support = User.objects.create_user(
            username="test_support",
            email="support@example.com",
            password="SecurePass@9876",
            role=User.Role.SUPPORT
        )

        self.ticket1.assigned_to = support
        self.ticket1.save()

        self.client.force_authenticate(user=support)

        # Access assigned ticket
        response = self.client.get(
            f"/api/tickets/{self.ticket1.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data["id"],
            self.ticket1.id
        )

        # Attempt to access unassigned ticket
        response = self.client.get(
            f"/api/tickets/{self.ticket2.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

# Ticket Assignment Tests

class TicketAssignmentTests(APITestCase):

    def setUp(self):

        self.admin = User.objects.create_user(
            username="test_admin",
            email="admin@example.com",
            password="SecurePass@9876",
            role=User.Role.ADMIN,
            is_staff=True
        )

        self.customer = User.objects.create_user(
            username="test_customer",
            email="customer@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        self.support = User.objects.create_user(
            username="test_support",
            email="support@example.com",
            password="SecurePass@9876",
            role=User.Role.SUPPORT
        )

        self.ticket = Ticket.objects.create(
            title="Damaged Product",
            description="Customer received a damaged product.",
            customer=self.customer,
            status="OPEN",
            priority="HIGH"
        )

    def test_admin_can_assign_ticket(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"/api/tickets/{self.ticket.id}/assign/",
            {"assigned_to": self.support.id},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.assigned_to,
            self.support
        )

    def test_admin_cannot_assign_ticket_to_customer(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"/api/tickets/{self.ticket.id}/assign/",
            {"assigned_to": self.customer.id},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertIn("assigned_to", response.data)

        self.ticket.refresh_from_db()

        self.assertIsNone(self.ticket.assigned_to)




    def test_non_admin_cannot_assign_ticket(self):

        for user in [self.customer, self.support]:

            with self.subTest(role=user.role):

                self.client.force_authenticate(user=user)

                response = self.client.post(
                    f"/api/tickets/{self.ticket.id}/assign/",
                    {"assigned_to": self.support.id},
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

                self.ticket.refresh_from_db()

                self.assertIsNone(
                    self.ticket.assigned_to
                )

# Ticket Status Transition Tests

class TicketStatusTests(APITestCase):

    def setUp(self):

        self.customer = User.objects.create_user(
            username="test_customer",
            email="customer@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        self.support = User.objects.create_user(
            username="test_support",
            email="support@example.com",
            password="SecurePass@9876",
            role=User.Role.SUPPORT
        )

        self.ticket = Ticket.objects.create(
            title="Damaged Product",
            description="Customer received a damaged product.",
            customer=self.customer,
            assigned_to=self.support,
            status="OPEN",
            priority="HIGH"
        )

    def test_valid_status_transitions(self):

        self.client.force_authenticate(user=self.support)

        statuses = [
            "IN_PROGRESS",
            "RESOLVED",
            "CLOSED"
        ]

        for new_status in statuses:

            response = self.client.patch(
                f"/api/tickets/{self.ticket.id}/",
                {"status": new_status},
                format="json"
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK
            )

            self.ticket.refresh_from_db()

            self.assertEqual(
                self.ticket.status,
                new_status
            )

    def test_invalid_status_transitions(self):

        self.client.force_authenticate(user=self.support)

        for new_status in ["RESOLVED", "CLOSED"]:

            with self.subTest(new_status=new_status):

                response = self.client.patch(
                    f"/api/tickets/{self.ticket.id}/",
                    {"status": new_status},
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertIn("status", response.data)

                self.ticket.refresh_from_db()

                self.assertEqual(
                    self.ticket.status,
                    "OPEN"
                )

    def test_admin_can_reopen_closed_ticket(self):

        admin = User.objects.create_user(
            username="test_admin",
            email="admin@example.com",
            password="SecurePass@9876",
            role=User.Role.ADMIN,
            is_staff=True
        )

        # Prepare a closed ticket
        self.ticket.status = "CLOSED"
        self.ticket.save()

        self.client.force_authenticate(user=admin)

        response = self.client.patch(
            f"/api/tickets/{self.ticket.id}/",
            {"status": "OPEN"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.ticket.refresh_from_db()

        self.assertEqual(self.ticket.status, "OPEN")

        self.assertEqual(
            self.ticket.customer,
            self.customer
        )

        self.assertEqual(
            self.ticket.assigned_to,
            self.support
        )


    def test_non_admin_cannot_reopen_closed_ticket(self):

        self.ticket.status = "CLOSED"
        self.ticket.save()

        test_cases = [
            (self.support, status.HTTP_400_BAD_REQUEST),
            (self.customer, status.HTTP_403_FORBIDDEN)
        ]

        for user, expected_status in test_cases:

            with self.subTest(role=user.role):

                self.client.force_authenticate(user=user)

                response = self.client.patch(
                    f"/api/tickets/{self.ticket.id}/",
                    {"status": "OPEN"},
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    expected_status
                )

                self.ticket.refresh_from_db()

                self.assertEqual(
                    self.ticket.status,
                    "CLOSED"
                )

    def test_support_cannot_update_restricted_fields(self):

        self.client.force_authenticate(user=self.support)

        test_cases = {
            "title": "Modified Title",
            "description": "Modified Description",
            "priority": "LOW",
            "assigned_to": self.customer.id
        }

        for field, value in test_cases.items():

            with self.subTest(field=field):

                response = self.client.patch(
                    f"/api/tickets/{self.ticket.id}/",
                    {field: value},
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST
                )

                self.assertIn(field, response.data)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.title,
            "Damaged Product"
        )

        self.assertEqual(
            self.ticket.description,
            "Customer received a damaged product."
        )

        self.assertEqual(self.ticket.priority, "HIGH")

        self.assertEqual(
            self.ticket.assigned_to,
            self.support
        )


# Ticket Comment Tests

class TicketCommentTests(APITestCase):

    def setUp(self):

        self.customer = User.objects.create_user(
            username="test_customer",
            email="customer@example.com",
            password="SecurePass@9876",
            role=User.Role.CUSTOMER
        )

        self.support = User.objects.create_user(
            username="test_support",
            email="support@example.com",
            password="SecurePass@9876",
            role=User.Role.SUPPORT
        )

        self.ticket = Ticket.objects.create(
            title="Delivery Issue",
            description="Product not received.",
            customer=self.customer,
            assigned_to=self.support,
            status="OPEN",
            priority="HIGH"
        )

    def test_customer_can_create_comment(self):

        self.client.force_authenticate(
            user=self.customer
        )

        response = self.client.post(
            f"/api/tickets/{self.ticket.id}/comments/create/",
            {"message": "My order ID is ORD-12345."},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        comment = TicketComment.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(comment.ticket, self.ticket)

        self.assertEqual(comment.author, self.customer)

        self.assertEqual(
            comment.message,
            "My order ID is ORD-12345."
        )

    def test_support_can_create_comment(self):

        self.client.force_authenticate(
            user=self.support
        )

        response = self.client.post(
            f"/api/tickets/{self.ticket.id}/comments/create/",
            {
                "message": "Could you please provide your order ID?"
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        comment = TicketComment.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(comment.ticket, self.ticket)

        self.assertEqual(comment.author, self.support)

        self.assertEqual(
            comment.message,
            "Could you please provide your order ID?"
        )

    def test_admin_can_create_comment(self):

        admin = User.objects.create_user(
            username="test_admin",
            email="admin@example.com",
            password="SecurePass@9876",
            role=User.Role.ADMIN,
            is_staff=True
        )

        self.client.force_authenticate(user=admin)

        response = self.client.post(
            f"/api/tickets/{self.ticket.id}/comments/create/",
            {
                "message": "We are monitoring your complaint."
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        comment = TicketComment.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(comment.ticket, self.ticket)

        self.assertEqual(comment.author, admin)

        self.assertEqual(
            comment.message,
            "We are monitoring your complaint."
        )

    def test_unauthorized_users_cannot_create_comments(self):

        for role in [User.Role.CUSTOMER, User.Role.SUPPORT]:

            user = User.objects.create_user(
                username=f"unauthorized_{role}",
                email=f"unauthorized_{role}@example.com",
                password="SecurePass@9876",
                role=role
            )

            with self.subTest(role=role):

                self.client.force_authenticate(user=user)

                response = self.client.post(
                    f"/api/tickets/{self.ticket.id}/comments/create/",
                    {"message": "Unauthorized comment."},
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

                self.assertFalse(
                    TicketComment.objects.filter(
                        ticket=self.ticket
                    ).exists()
                )
    
    def test_ticket_participants_can_view_comments(self):

        comment1 = TicketComment.objects.create(
            ticket=self.ticket,
            author=self.support,
            message="Please provide your order ID."
        )

        comment2 = TicketComment.objects.create(
            ticket=self.ticket,
            author=self.customer,
            message="My order ID is ORD-12345."
        )

        for user in [self.customer, self.support]:

            with self.subTest(role=user.role):

                self.client.force_authenticate(user=user)

                response = self.client.get(
                    f"/api/tickets/{self.ticket.id}/comments/"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

                comment_ids = [
                    comment["id"] for comment in response.data
                ]

                self.assertCountEqual(
                    comment_ids,
                    [comment1.id, comment2.id]
                )

    def test_unauthorized_users_cannot_view_comments(self):

        TicketComment.objects.create(
            ticket=self.ticket,
            author=self.customer,
            message="My order ID is ORD-12345."
        )

        for role in [User.Role.CUSTOMER, User.Role.SUPPORT]:

            user = User.objects.create_user(
                username=f"unauthorized_{role}",
                email=f"unauthorized_{role}@example.com",
                password="SecurePass@9876",
                role=role
            )

            with self.subTest(role=role):

                self.client.force_authenticate(user=user)

                response = self.client.get(
                    f"/api/tickets/{self.ticket.id}/comments/"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND
                )