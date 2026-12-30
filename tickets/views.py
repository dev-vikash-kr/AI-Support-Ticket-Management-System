import logging
import httpx

from django.conf import settings
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from .models import (
    Ticket,
    TicketComment,
    TicketAIAnalysis
)

from .serializers import (
    TicketSerializer,
    TicketAssignmentSerializer,
    TicketCommentSerializer,
    TicketAIAnalysisSerializer
)

from .permissions import (
    IsCustomer,
    TicketObjectPermission,
    IsAdmin
)

from .services.ai_service import (
    analyze_and_save_ticket,
    AIServiceError,
    generate_reply_for_ticket
)

logger = logging.getLogger(__name__)


# Create your views here.

# Create Ticket API Views Here :----
class CreateTicketAPIView(generics.CreateAPIView):

    serializer_class = TicketSerializer
    permission_classes = [IsCustomer]

    def perform_create(self, serializer):

        # Save the original ticket first.
        ticket = serializer.save(
            customer=self.request.user,
            status="OPEN",
            assigned_to=None
        )

        # Skip AI if disabled or not configured.
        if not settings.AI_AUTO_ANALYSIS_ENABLED:
            return

        if not settings.GEMINI_API_KEY:
            logger.warning("Gemini API key is missing.")
            return

        # Generate and save AI analysis.
        try:

            analyze_and_save_ticket(ticket)

        except (AIServiceError, httpx.RequestError):

            logger.warning(
                "AI analysis failed for ticket %s",
                ticket.id
            )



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




# AI Analysis Retrieval  View API here :---

class TicketAIAnalysisAPIView(generics.RetrieveAPIView):

    serializer_class = TicketAIAnalysisSerializer
    permission_classes = [IsAuthenticated]

    lookup_field = "ticket_id"

    def get_queryset(self):

        user = self.request.user

        if user.role == "ADMIN":
            return TicketAIAnalysis.objects.all()

        elif user.role == "SUPPORT":
            return TicketAIAnalysis.objects.filter(
                ticket__assigned_to=user
            )

        raise PermissionDenied(
            "You are not allowed to view AI analysis."
        )


# Create AI Reply Generation View API here :---

class TicketAIReplyAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, ticket_id):

        user = request.user

        # Role-based ticket access.
        if user.role == "ADMIN":

            tickets = Ticket.objects.all()

        elif user.role == "SUPPORT":

            tickets = Ticket.objects.filter(
                assigned_to=user
            )

        else:

            raise PermissionDenied(
                "You are not allowed to generate AI replies."
            )

        ticket = get_object_or_404(
            tickets,
            id=ticket_id
        )

        # Check AI configuration.
        if (
            not settings.AI_REPLY_GENERATION_ENABLED
            or not settings.GEMINI_API_KEY
        ):
            return Response(
                {"detail": "AI reply generation is unavailable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        # Generate suggested reply.
        try:

            result = generate_reply_for_ticket(ticket)

        except (AIServiceError, httpx.RequestError):

            logger.warning(
                "AI reply generation failed for ticket %s",
                ticket.id
            )

            return Response(
                {"detail": "AI service is currently unavailable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response({
            "ticket_id": ticket.id,
            "suggested_reply": result["suggested_reply"]
        }, status=status.HTTP_200_OK)