from rest_framework import generics, permissions
from .models import DeliveryAttempt
from .serializers import DeliveryAttemptSerializer

class DeliveryAttemptListView(generics.ListAPIView):
    serializer_class = DeliveryAttemptSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return DeliveryAttempt.objects.filter(event__endpoint__user=self.request.user).select_related("event")
