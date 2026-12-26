from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from .models import Ticket
from .serializers import TicketSerializer, TicketAssignmentSerializer
from .permissions import IsCustomer, TicketObjectPermission, IsAdmin
from rest_framework.response import Response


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