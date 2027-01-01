from rest_framework import serializers
from .models import WebhookEventModel

class WebhookEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEventModel
        fields = ["id", "endpoint", "event_type", "payload", "idempotency_key", "status", "next_retry_at", "created_at"]
        # The view handles duplicates (returns the original event with 200).
        validators = []
        read_only_fields = ["id", "status", "next_retry_at", "created_at"]
