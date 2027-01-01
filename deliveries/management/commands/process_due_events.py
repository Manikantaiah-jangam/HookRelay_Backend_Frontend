from django.core.management.base import BaseCommand
from django.utils import timezone
from events.models import WebhookEventModel
from deliveries.services import deliver_event

class Command(BaseCommand):
    help = "Deliver pending webhook events whose retry time has arrived."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        ids = list(WebhookEventModel.objects.filter(status=WebhookEventModel.Status.PENDING,
                    next_retry_at__lte=timezone.now(), endpoint__is_active=True)
                    .order_by("next_retry_at").values_list("id", flat=True)[:options["limit"]])
        delivered = 0
        for event_id in ids:
            try:
                if deliver_event(event_id) is not None:
                    delivered += 1
            except Exception as exc:  # one bad event must not stop the batch
                self.stderr.write(f"Event {event_id}: {exc}")
        self.stdout.write(self.style.SUCCESS(f"Made {delivered} delivery attempt(s)."))
