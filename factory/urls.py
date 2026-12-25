from django.contrib import admin
from django.urls import path

from hr.views import dashboard, requests_list, request_create, request_review
urlpatterns = [
    path('', dashboard),
    path("requests/", requests_list, name="requests_list"),
    path("requests/new/", request_create, name="request_create"),
    path("requests/<int:pk>/review/", request_review, name="request_review"),
    path('admin/', admin.site.urls),
]
