from django.shortcuts import render

# Create your views here.
from rest_framework import viewsets, permissions
from .serializers import TestSerializer, TestAttemptSerializer
from a_tests.models import Test, TestAttempt

class TestViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Test.objects.filter(private=False).order_by('-created_at')
    serializer_class = TestSerializer
    permission_classes = [permissions.AllowAny]  # публичные тесты без входа

class MyAttemptsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TestAttemptSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return TestAttempt.objects.filter(user=self.request.user).order_by('-completed_at')