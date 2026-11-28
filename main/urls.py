from django.urls import path, include
from rest_framework.routers import DefaultRouter
from main.views import (
    PromotionViewSet,
    CategoryViewSet,
    RegionViewSet,
    TagViewSet,
    TelegramChannelViewSet,
)

router = DefaultRouter()
router.register(r'promotions', PromotionViewSet, basename='promotion')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'regions', RegionViewSet, basename='region')
router.register(r'tags', TagViewSet, basename='tag')
router.register(r'channels', TelegramChannelViewSet, basename='channel')

urlpatterns = [
    path('', include(router.urls)),
]
