from django.urls import path
from .views import WebhookEventDetailView, WebhookEventListCreateView
urlpatterns = [
    path("", WebhookEventListCreateView.as_view(), name="event-list-create"),
    path("<int:pk>/", WebhookEventDetailView.as_view(), name="event-detail"),
]
