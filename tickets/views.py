from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from .models import Ticket, TicketComment
from .serializers import TicketSerializer, TicketAssignmentSerializer, TicketCommentSerializer
from .permissions import IsCustomer, TicketObjectPermission, IsAdmin
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied



# Create your views here.

# Create Ticket API Views Here :----

class CreateTicketAPIView(generics.CreateAPIView):

    serializer_class = TicketSerializer
    permission_classes = [IsCustomer]

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


# Create Ticket List API Views Here :----

class TicketListAPIView(generics.ListAPIView):
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.role == 'CUSTOMER':
            return Ticket.objects.filter(customer=user)

        elif user.role == 'SUPPORT':
            return Ticket.objects.filter(assigned_to=user)

        return Ticket.objects.all()

# Create Ticket Details via a ID Views Here :---

class TicketDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated, TicketObjectPermission]

    def get_queryset(self):
        user = self.request.user

        if user.role == 'CUSTOMER':
            return Ticket.objects.filter(customer=user)

        elif user.role == 'SUPPORT':
            return Ticket.objects.filter(assigned_to=user)

        return Ticket.objects.all()



# Ticket Assign Viwes API Here :----


class AssignTicketAPIView(generics.GenericAPIView):
    queryset = Ticket.objects.all()
    serializer_class = TicketAssignmentSerializer
    permission_classes = [IsAdmin]

    def post(self, request, *args, **kwargs):
        ticket = self.get_object()

        serializer = self.get_serializer(
            ticket,
            data=request.data
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# RetrieveAPIView
# RetrieveUpdateAPIView
# RetrieveUpdateDestroyAPIView






# Ticket Comments Views API Here :----

class TicketCommentCreateAPIView(generics.CreateAPIView):

    serializer_class = TicketCommentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):

        ticket = get_object_or_404(
            Ticket,
            id=self.kwargs["ticket_id"]
        )

        user = self.request.user

        if user.role == "CUSTOMER":

            if ticket.customer_id != user.id:
                raise PermissionDenied(
                    "You can only comment on your own tickets."
                )

        elif user.role == "SUPPORT":

            if ticket.assigned_to_id != user.id:
                raise PermissionDenied(
                    "You can only comment on assigned tickets."
                )

        elif user.role != "ADMIN":

            raise PermissionDenied(
                "You are not allowed to comment."
            )

        serializer.save(
            ticket=ticket,
            author=user
        )



# Ticket Comments List Views API Here :----


class TicketCommentListAPIView(generics.ListAPIView):

    serializer_class = TicketCommentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        user = self.request.user
        ticket_id = self.kwargs["ticket_id"]

        tickets = Ticket.objects.all()

        if user.role == "CUSTOMER":
            tickets = tickets.filter(customer=user)

        elif user.role == "SUPPORT":
            tickets = tickets.filter(assigned_to=user)

        elif user.role != "ADMIN":
            tickets = tickets.none()

        ticket = get_object_or_404(
            tickets,
            id=ticket_id
        )

        return TicketComment.objects.filter(
            ticket=ticket
        ).select_related("author").order_by("created_at", "id")

