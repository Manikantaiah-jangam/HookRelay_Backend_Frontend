from rest_framework import serializers
from .models import DeliveryAttempt

class DeliveryAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryAttempt
        fields = ["id", "event", "attempt_number", "response_status", "response_body", "success", "attempted_at"]
        read_only_fields = fields
