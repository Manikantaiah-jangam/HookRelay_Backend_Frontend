from django.db import IntegrityError, transaction
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import WebhookEventModel
from .serializers import WebhookEventSerializer

class WebhookEventListCreateView(generics.ListCreateAPIView):
    serializer_class = WebhookEventSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WebhookEventModel.objects.filter(endpoint__user=self.request.user).select_related("endpoint")

    def create(self, request, *args, **kwargs):
        input_serializer = self.get_serializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        endpoint = input_serializer.validated_data["endpoint"]
        if endpoint.user_id != request.user.id:
            return Response({"error": "You do not own this endpoint."}, status=status.HTTP_403_FORBIDDEN)

        key = input_serializer.validated_data["idempotency_key"]
        existing = WebhookEventModel.objects.filter(endpoint=endpoint, idempotency_key=key).first()
        if existing:
            return Response(self.get_serializer(existing).data, status=status.HTTP_200_OK)

        try:
            with transaction.atomic():
                event = input_serializer.save()
        except IntegrityError:
            # Another simultaneous request may have inserted the same endpoint/key.
            event = WebhookEventModel.objects.get(endpoint=endpoint, idempotency_key=key)
            return Response(self.get_serializer(event).data, status=status.HTTP_200_OK)
        return Response(self.get_serializer(event).data, status=status.HTTP_201_CREATED)

class WebhookEventDetailView(generics.RetrieveAPIView):
    serializer_class = WebhookEventSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WebhookEventModel.objects.filter(endpoint__user=self.request.user).select_related("endpoint")
