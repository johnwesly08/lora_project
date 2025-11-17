from django.urls import path
from . import views

urlpatterns = [
    path('devices/', views.device_list, name='device-list'),
    path('devices/<str:device_id>/', views.device_detail, name='device-detail'),
    path('messages/', views.message_list, name='message-list'),
    path('statistics/', views.statistics, name='statistics'),
    path('receive-message/', views.receive_message, name='receive-message'),
    path('health/', views.health_check, name='health-check'),
    path('hub-message/', views.hub_message_received, name='hub-message-received'),
]