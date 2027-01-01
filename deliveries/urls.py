from django.urls import path
from .views import DeliveryAttemptListView
urlpatterns = [path("attempts/", DeliveryAttemptListView.as_view(), name="delivery-attempt-list")]
