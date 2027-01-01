from django.db import models
from django.utils import timezone
from endpoints.models import WebhookEndpoint

class WebhookEventModel(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        DELIVERED = "delivered", "Delivered"
        FAILED = "failed", "Failed"

    endpoint = models.ForeignKey(WebhookEndpoint, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=150)
    payload = models.JSONField()
    idempotency_key = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    next_retry_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["endpoint", "idempotency_key"], name="unique_endpoint_idempotency_key")]
        indexes = [models.Index(fields=["status", "next_retry_at"], name="event_due_idx")]

    def __str__(self):
        return f"{self.event_type} #{self.pk} ({self.status})"
