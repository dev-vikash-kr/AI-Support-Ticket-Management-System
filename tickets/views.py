import logging
import httpx

from django.conf import settings
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from django.db.models import Count, Q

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



# Admin Dashboard API

class AdminDashboardAPIView(APIView):

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):

        statistics = Ticket.objects.aggregate(

            total_tickets=Count("id"),

            open_tickets=Count(
                "id", filter=Q(status="OPEN")
            ),

            in_progress_tickets=Count(
                "id", filter=Q(status="IN_PROGRESS")
            ),

            resolved_tickets=Count(
                "id", filter=Q(status="RESOLVED")
            ),

            closed_tickets=Count(
                "id", filter=Q(status="CLOSED")
            ),

            unassigned_tickets=Count(
                "id", filter=Q(assigned_to__isnull=True)
            ),

            # New: Priority-wise statistics

            low_priority_tickets=Count(
                "id", filter=Q(priority="LOW")
            ),

            medium_priority_tickets=Count(
                "id", filter=Q(priority="MEDIUM")
            ),

            high_priority_tickets=Count(
                "id", filter=Q(priority="HIGH")
            ),

            urgent_priority_tickets=Count(
                "id", filter=Q(priority="URGENT")
            ),
        )

          # AI category statistics

        category_statistics = list(
            TicketAIAnalysis.objects
            .values("category")
            .annotate(total=Count("id"))
            .order_by("-total")
        )

        # AI sentiment statistics

        sentiment_statistics = list(
            TicketAIAnalysis.objects
            .values("sentiment")
            .annotate(total=Count("id"))
            .order_by("-total")
        )

        # AI analysis coverage

        analyzed_tickets = TicketAIAnalysis.objects.count()

        statistics["ai_analyzed_tickets"] = analyzed_tickets

        statistics["ai_unanalyzed_tickets"] = (
            statistics["total_tickets"] - analyzed_tickets
        )

        statistics["category_statistics"] = category_statistics
        statistics["sentiment_statistics"] = sentiment_statistics
        return Response(statistics)




    


# Support Employee Dashboard API

class SupportDashboardAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != "SUPPORT":
            raise PermissionDenied(
                "Only support employees can access this dashboard."
            )

        statistics = Ticket.objects.filter(
            assigned_to=request.user
        ).aggregate(

            total_assigned_tickets=Count("id"),

            open_tickets=Count(
                "id", filter=Q(status="OPEN")
            ),

            in_progress_tickets=Count(
                "id", filter=Q(status="IN_PROGRESS")
            ),

            resolved_tickets=Count(
                "id", filter=Q(status="RESOLVED")
            ),

            closed_tickets=Count(
                "id", filter=Q(status="CLOSED")
            ),

            urgent_tickets=Count(
                "id", filter=Q(priority="URGENT")
            ),
        )

        return Response(statistics)


# Customer Dashboard API

class CustomerDashboardAPIView(APIView):

    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request):

        statistics = Ticket.objects.filter(
            customer=request.user
        ).aggregate(

            total_tickets=Count("id"),

            open_tickets=Count(
                "id", filter=Q(status="OPEN")
            ),

            in_progress_tickets=Count(
                "id", filter=Q(status="IN_PROGRESS")
            ),

            resolved_tickets=Count(
                "id", filter=Q(status="RESOLVED")
            ),

            closed_tickets=Count(
                "id", filter=Q(status="CLOSED")
            ),
        )

        return Response(statistics)