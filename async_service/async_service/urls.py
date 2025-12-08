# async_service/async_service/urls.py
from django.contrib import admin
from django.urls import path
from app.views import calculate_composition

urlpatterns = [
    path('admin/', admin.site.urls),
    path('calculate/', calculate_composition, name='calculate'),
]