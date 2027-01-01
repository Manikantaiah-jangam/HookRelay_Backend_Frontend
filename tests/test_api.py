from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from endpoints.models import WebhookEndpoint
from events.models import WebhookEventModel
from deliveries.models import DeliveryAttempt

User = get_user_model()

class HookRelayAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="alice", password="StrongPass123!")
        self.other = User.objects.create_user(username="bob", password="StrongPass123!")
        self.endpoint = WebhookEndpoint.objects.create(user=self.user, name="local", url="https://example.com/hook", secret="test-secret")
        self.client.force_authenticate(self.user)

    def event_payload(self, endpoint=None, key="order-1"):
        return {"endpoint": endpoint or self.endpoint.pk, "event_type": "order.created", "payload": {"order": 1}, "idempotency_key": key}

    def test_registration_and_jwt_login(self):
        response = self.client.post("/api/auth/register/", {"username": "new-user", "email": "n@example.com", "password": "StrongPass123!"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        login = self.client.post("/api/token/", {"username": "new-user", "password": "StrongPass123!"}, format="json")
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertIn("access", login.data)
        self.assertIn("refresh", login.data)

    def test_endpoint_isolation(self):
        self.assertEqual(self.client.get("/api/endpoints/").status_code, 200)
        self.assertEqual(len(self.client.get("/api/endpoints/").data), 1)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f"/api/endpoints/{self.endpoint.pk}/").status_code, 404)

    def test_idempotency_same_endpoint_same_key_returns_existing_event(self):
        first = self.client.post("/api/events/", self.event_payload(), format="json")
        second = self.client.post("/api/events/", self.event_payload(), format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(WebhookEventModel.objects.count(), 1)

    def test_different_key_creates_event(self):
        self.client.post("/api/events/", self.event_payload(key="one"), format="json")
        second = self.client.post("/api/events/", self.event_payload(key="two"), format="json")
        self.assertEqual(second.status_code, 201)
        self.assertEqual(WebhookEventModel.objects.count(), 2)

    def test_same_key_on_different_endpoint_is_allowed(self):
        other_endpoint = WebhookEndpoint.objects.create(user=self.user, name="second", url="https://example.org/hook", secret="s")
        self.client.post("/api/events/", self.event_payload(key="shared"), format="json")
        response = self.client.post("/api/events/", self.event_payload(endpoint=other_endpoint.pk, key="shared"), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(WebhookEventModel.objects.count(), 2)

    def test_cannot_create_event_for_another_users_endpoint(self):
        foreign = WebhookEndpoint.objects.create(user=self.other, name="private", url="https://example.net", secret="s")
        response = self.client.post("/api/events/", self.event_payload(endpoint=foreign.pk), format="json")
        self.assertEqual(response.status_code, 403)

    def test_delivery_attempts_are_private(self):
        event = WebhookEventModel.objects.create(endpoint=self.endpoint, event_type="x", payload={}, idempotency_key="k")
        DeliveryAttempt.objects.create(event=event, attempt_number=1, success=True)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/deliveries/attempts/").data, [])
