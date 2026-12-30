from rest_framework import serializers
from .models import Ticket, TicketComment
from .models import TicketAIAnalysis



class TicketSerializer(serializers.ModelSerializer):

    class Meta:
        model = Ticket
        fields = "__all__"
        read_only_fields = [
            "id",
            "customer",
            "created_at",
            "updated_at"
        ]

    def validate(self, attrs):

        request = self.context.get("request")

        # SUPPORT can only update status.
        if request and request.method in ["PUT", "PATCH"]:

            if request.user.role == "SUPPORT":

                for field in attrs:

                    if field != "status":

                        raise serializers.ValidationError({
                            field: "Support can only update ticket status."
                        })

        # Ticket status transition validation.
        if self.instance and "status" in attrs:

            current_status = self.instance.status
            new_status = attrs["status"]

            allowed_transitions = {
                "OPEN": ["IN_PROGRESS"],
                "IN_PROGRESS": ["RESOLVED"],
                "RESOLVED": ["CLOSED"],
                "CLOSED": [],
            }

            # Only ADMIN can reopen closed tickets.
            if request and request.user.role == "ADMIN":

                allowed_transitions["CLOSED"] = ["OPEN"]

            # Validate status transition.
            if current_status != new_status:

                if new_status not in allowed_transitions.get(
                    current_status, []
                ):

                    raise serializers.ValidationError({
                        "status": (
                            f"Cannot change status from "
                            f"{current_status} to {new_status}."
                        )
                    })

        return attrs









# Create Ticket Assignment Serializer

class TicketAssignmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Ticket
        fields = ["assigned_to"]

    def validate_assigned_to(self, value):
        if value.role != "SUPPORT":
            raise serializers.ValidationError(
                "Ticket can only be assigned to a SUPPORT user."
            )

        return value


# Create Ticket Comments Serialization Here :---

class TicketCommentSerializer(serializers.ModelSerializer):

    author_username = serializers.CharField(
        source="author.username",
        read_only=True
    )

    class Meta:
        model = TicketComment

        fields = [
            "id",
            "ticket",
            "author",
            "author_username",
            "message",
            "created_at"
        ]

        read_only_fields = [
            "id",
            "ticket",
            "author",
            "created_at"
        ]






# Create AI Analysis Serializer

class TicketAIAnalysisSerializer(serializers.ModelSerializer):

    class Meta:
        model = TicketAIAnalysis

        fields = [
            "id",
            "ticket",
            "summary",
            "category",
            "suggested_priority",
            "sentiment",
            "created_at",
            "updated_at"
        ]

        read_only_fields = fields