from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TestViewSet, MyAttemptsViewSet

router = DefaultRouter()
router.register(r'tests', TestViewSet, basename='test')
router.register(r'attempts', MyAttemptsViewSet, basename='attempt')

urlpatterns = [
    path('', include(router.urls)),
    # Аутентификация Django уже работает через /login/, /register/
    # DRF будет использовать те же сессии
]