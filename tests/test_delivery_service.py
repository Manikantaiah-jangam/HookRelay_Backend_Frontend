from datetime import timedelta
from unittest.mock import Mock, patch
from django.test import TestCase, override_settings
from django.utils import timezone
from django.contrib.auth import get_user_model
from endpoints.models import WebhookEndpoint
from events.models import WebhookEventModel
from deliveries.models import DeliveryAttempt
from deliveries.services import calculate_retry_delay, deliver_event

class DeliveryServiceTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="sender", password="StrongPass123!")
        endpoint = WebhookEndpoint.objects.create(user=user, name="sink", url="https://receiver.example/hook", secret="secret")
        self.event = WebhookEventModel.objects.create(endpoint=endpoint, event_type="test", payload={"ok": True}, idempotency_key="d-1")

    @override_settings(WEBHOOK_BASE_DELAY_SECONDS=10, WEBHOOK_MAX_DELAY_SECONDS=300, WEBHOOK_MAX_ATTEMPTS=5, WEBHOOK_TIMEOUT=3)
    @patch("deliveries.services.requests.post")
    def test_success_marks_event_delivered(self, post):
        post.return_value = Mock(status_code=204, text="", headers={})
        attempt = deliver_event(self.event.pk)
        self.event.refresh_from_db()
        self.assertTrue(attempt.success)
        self.assertEqual(self.event.status, WebhookEventModel.Status.DELIVERED)
        self.assertEqual(self.event.attempts.count(), 1)

    @override_settings(WEBHOOK_BASE_DELAY_SECONDS=10, WEBHOOK_MAX_DELAY_SECONDS=300, WEBHOOK_MAX_ATTEMPTS=5, WEBHOOK_TIMEOUT=3)
    @patch("deliveries.services.requests.post")
    def test_server_error_schedules_retry(self, post):
        post.return_value = Mock(status_code=503, text="unavailable", headers={})
        deliver_event(self.event.pk)
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, WebhookEventModel.Status.PENDING)
        self.assertGreater(self.event.next_retry_at, timezone.now())
        self.assertEqual(self.event.attempts.count(), 1)

    @override_settings(WEBHOOK_BASE_DELAY_SECONDS=10, WEBHOOK_MAX_DELAY_SECONDS=300, WEBHOOK_MAX_ATTEMPTS=5, WEBHOOK_TIMEOUT=3)
    @patch("deliveries.services.requests.post")
    def test_non_retryable_4xx_fails_immediately(self, post):
        post.return_value = Mock(status_code=400, text="bad request", headers={})
        deliver_event(self.event.pk)
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, WebhookEventModel.Status.FAILED)

    def test_exponential_backoff_values(self):
        with self.settings(WEBHOOK_BASE_DELAY_SECONDS=10, WEBHOOK_MAX_DELAY_SECONDS=300):
            self.assertEqual(calculate_retry_delay(2), 10)
            self.assertEqual(calculate_retry_delay(3), 20)
            self.assertEqual(calculate_retry_delay(4), 40)
            self.assertEqual(calculate_retry_delay(5), 80)

    @patch("deliveries.services.requests.post")
    def test_redirect_is_not_followed(self, post):
        post.return_value = Mock(status_code=302, text="", headers={})
        deliver_event(self.event.pk)
        self.assertFalse(post.call_args.kwargs["allow_redirects"])
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, WebhookEventModel.Status.FAILED)
