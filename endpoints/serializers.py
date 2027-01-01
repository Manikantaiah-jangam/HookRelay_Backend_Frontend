from rest_framework import serializers
from .models import WebhookEndpoint

class WebhookEndpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEndpoint
        fields = ["id", "name", "url", "secret", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {"secret": {"write_only": True}}
