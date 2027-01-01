from django.urls import path
from .views import EndpointDetailView, EndpointListCreateView
urlpatterns = [
    path("", EndpointListCreateView.as_view(), name="endpoint-list-create"),
    path("<int:pk>/", EndpointDetailView.as_view(), name="endpoint-detail"),
]
