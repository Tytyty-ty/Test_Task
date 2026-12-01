from django.urls import path
from api import views

urlpatterns = [
    path('api/', views.index, name='api_index'),
]
