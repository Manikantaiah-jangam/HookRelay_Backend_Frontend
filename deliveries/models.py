from django.db import models
from events.models import WebhookEventModel

class DeliveryAttempt(models.Model):
    event = models.ForeignKey(WebhookEventModel, on_delete=models.CASCADE, related_name="attempts")
    attempt_number = models.PositiveIntegerField()
    response_status = models.PositiveSmallIntegerField(null=True, blank=True)
    response_body = models.TextField(blank=True)
    success = models.BooleanField(default=False)
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["attempt_number"]
        constraints = [models.UniqueConstraint(fields=["event", "attempt_number"], name="unique_event_attempt_number")]

    def __str__(self):
        return f"Event {self.event_id} attempt {self.attempt_number}"
