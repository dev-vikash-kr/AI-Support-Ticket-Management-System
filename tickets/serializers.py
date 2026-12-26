from rest_framework import serializers
from .models import Ticket


class TicketSerializer(serializers.ModelSerializer):

    class Meta:
        model = Ticket
        fields = '__all__'
        read_only_fields = [
            'id',
            'customer',
            'created_at',
            'updated_at'
        ]


# Create Ticket Assignment Serializer

class TicketAssignmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Ticket
        fields = ['assigned_to']

    def validate_assigned_to(self, value):
        if value.role != 'SUPPORT':
            raise serializers.ValidationError(
                "Ticket can only be assigned to a SUPPORT user."
            )

        return value
    