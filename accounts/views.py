from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, generics
from .serializers import RegisterSerializer, CustomerSerializer, SupportUserCreateSerializer
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth import get_user_model
from .permissions import IsAdmin


# Register API Views Here :------

class RegisterAPIView(APIView):

    authentication_classes = []
    permission_classes = []

    def post(self, request):

        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()

            return Response(
                {
                    "message": "User registered successfully.",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "role": user.role
                    }
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# Profile Views Here :-----

class ProfileAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role
        })


# Account Logout View Here :----

class LogoutAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return Response(
                {"error": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            token = RefreshToken(refresh_token)

            # Ensure the refresh token belongs to the logged-in user.

            if str(token.get('user_id')) != str(request.user.id):
                return Response(
                    {"error": "This token does not belong to the logged-in user."},
                    status=status.HTTP_403_FORBIDDEN
                )

            token.blacklist()

            return Response(
                {"message": "Logout successful."},
                status=status.HTTP_205_RESET_CONTENT
            )

        except TokenError:
            return Response(
                {"error": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST
            )


# Get List of Customer by ADMIN  Views Here :-----

User = get_user_model()

class CustomerListAPIView(APIView):

    permission_classes = [IsAdminUser]

    def get(self, request):

        # Check the custom ADMIN role
        if request.user.role != User.Role.ADMIN:
            return Response(
                {"error": "Only admins can view customers."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Fetch only registered customers
        customers = User.objects.filter(
            role=User.Role.CUSTOMER
        ).order_by('-date_joined')

        # Convert database objects into JSON
        serializer = CustomerSerializer(
            customers,
            many=True
        )

        return Response({
            "count": customers.count(),
            "customers": serializer.data
        })



# Support List API View By See ADMIN :---

class SupportListAPIView(APIView):

    permission_classes = [IsAdminUser]

    def get(self, request):

        # Check the custom ADMIN role
        if request.user.role != User.Role.ADMIN:
            return Response(
                {"error": "Only admins can view support employees."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Fetch only registered support employees
        support_users = User.objects.filter(
            role=User.Role.SUPPORT
        ).order_by('-date_joined')

        # Convert database objects into JSON
        serializer = CustomerSerializer(
            support_users,
            many=True
        )

        return Response({
            "count": support_users.count(),
            "support_users": serializer.data
        })



# Create the Support User View API (Only Admin)

class SupportUserCreateAPIView(generics.CreateAPIView):

    serializer_class = SupportUserCreateSerializer
    permission_classes = [IsAdmin]

    def perform_create(self, serializer):
        serializer.save()