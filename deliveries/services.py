import hashlib
import hmac
import json
from datetime import timedelta
import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from events.models import WebhookEventModel
from .models import DeliveryAttempt

RETRYABLE_STATUSES = {408, 429, 500, 502, 503, 504}


def calculate_retry_delay(next_attempt_number):
    """Attempt 1 is the first delivery. Before attempt 2 wait base*1, then base*2, etc."""
    exponent = max(0, next_attempt_number - 2)
    delay = settings.WEBHOOK_BASE_DELAY_SECONDS * (2 ** exponent)
    return min(delay, settings.WEBHOOK_MAX_DELAY_SECONDS)


def _signature(secret, body):
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def deliver_event(event_id):
    """Perform one delivery attempt and persist the result. Safe to call from a worker/command."""
    with transaction.atomic():
        event = WebhookEventModel.objects.select_for_update().select_related("endpoint").get(pk=event_id)
        if event.status in (WebhookEventModel.Status.DELIVERED, WebhookEventModel.Status.FAILED,
                            WebhookEventModel.Status.PROCESSING):
            return None
        if not event.endpoint.is_active:
            event.status = WebhookEventModel.Status.FAILED
            event.save(update_fields=["status"])
            return None
        event.status = WebhookEventModel.Status.PROCESSING
        event.save(update_fields=["status"])
        attempt_number = event.attempts.count() + 1
        body = json.dumps({"id": event.pk, "event_type": event.event_type, "payload": event.payload}, separators=(",", ":")).encode("utf-8")

    response_status = None
    response_body = ""
    success = False
    retry_after = None
    try:
        response = requests.post(
            event.endpoint.url,
            data=body,
            headers={"Content-Type": "application/json", "X-HookRelay-Event": str(event.pk),
                     "X-HookRelay-Signature": _signature(event.endpoint.secret, body)},
            timeout=settings.WEBHOOK_TIMEOUT,
            allow_redirects=False,  # a followed 302 turns POST into GET and looks "delivered"
        )
        response_status = response.status_code
        response_body = response.text[:4000]
        success = 200 <= response.status_code < 300
        retry_after = response.headers.get("Retry-After")
    except requests.RequestException as exc:
        response_body = str(exc)[:4000]
    except Exception as exc:  # never leave an event stuck in "processing"
        response_body = f"{type(exc).__name__}: {exc}"[:4000]

    with transaction.atomic():
        event = WebhookEventModel.objects.select_for_update().get(pk=event_id)
        DeliveryAttempt.objects.create(event=event, attempt_number=attempt_number,
                                       response_status=response_status, response_body=response_body, success=success)
        if success:
            event.status = WebhookEventModel.Status.DELIVERED
        elif attempt_number >= settings.WEBHOOK_MAX_ATTEMPTS or (response_status is not None and response_status not in RETRYABLE_STATUSES):
            event.status = WebhookEventModel.Status.FAILED
        else:
            event.status = WebhookEventModel.Status.PENDING
            delay = calculate_retry_delay(attempt_number + 1)
            if response_status == 429 and retry_after:
                try:
                    delay = min(max(1, int(retry_after)), settings.WEBHOOK_MAX_DELAY_SECONDS)
                except ValueError:
                    pass
            event.next_retry_at = timezone.now() + timedelta(seconds=delay)
        event.save(update_fields=["status", "next_retry_at"])
    return DeliveryAttempt.objects.get(event_id=event_id, attempt_number=attempt_number)
