"""
Admin AI Chat URL Configuration
"""
from django.urls import path
from .views import AdminAIChatView, AdminDashboardView, AdminAnalyticsView

app_name = 'admin_ai'

urlpatterns = [
    path('chat/', AdminAIChatView.as_view(), name='chat'),
    path('dashboard/', AdminDashboardView.as_view(), name='dashboard'),
    path('analytics/', AdminAnalyticsView.as_view(), name='analytics'),
]
