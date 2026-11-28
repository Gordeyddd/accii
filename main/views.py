from django.db.models import Count, Q
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter

from main.models import Category, Region, Tag, TelegramChannel, Promotion
from main.serializers import (
    CategorySerializer,
    RegionSerializer,
    TagSerializer,
    TelegramChannelSerializer,
    PromotionListSerializer,
    PromotionDetailSerializer,
)
from main.filters import PromotionFilter
from main.services.telegram_parser import TelegramWebScraper


@extend_schema_view(
    list=extend_schema(
        summary="Получить список акций с фильтрами",
        description="Возвращает пагинированный список акций с фильтрацией по категории, региону, тегам и поиску.",
        parameters=[
            OpenApiParameter('category', str, description='Слаг категории (например eda, gadgets)'),
            OpenApiParameter('region', str, description='Слаг региона (например almaty, moscow)'),
            OpenApiParameter('tag', str, description='Слаг тега (например skidka, novoe, 1-1)'),
            OpenApiParameter('search', str, description='Поисковый запрос по заголовку и тексту'),
            OpenApiParameter('has_discount', bool, description='Только с указанной скидкой'),
        ]
    ),
    retrieve=extend_schema(summary="Детальная информация об акции"),
)
class PromotionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Promotion.objects.filter(is_promo=True).select_related(
        'category', 'region', 'channel'
    ).prefetch_related('tags')
    filterset_class = PromotionFilter
    search_fields = ['title', 'clean_text', 'discount_info']
    ordering_fields = ['published_at', 'created_at', 'expires_at']
    ordering = ['-published_at']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PromotionDetailSerializer
        return PromotionListSerializer


@extend_schema(tags=['Categories'])
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Категории акций (еда, гаджеты, одежда и т.д.)
    """
    queryset = Category.objects.annotate(
        promotions_count=Count('promotions', filter=Q(promotions__is_promo=True))
    ).order_by('name')
    serializer_class = CategorySerializer
    lookup_field = 'slug'


@extend_schema(tags=['Regions'])
class RegionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Регионы и города акций
    """
    queryset = Region.objects.annotate(
        promotions_count=Count('promotions', filter=Q(promotions__is_promo=True))
    ).order_by('name')
    serializer_class = RegionSerializer
    lookup_field = 'slug'


@extend_schema(tags=['Tags'])
class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Теги акций (скидка, акция, 1+1, промокод и т.д.)
    """
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    lookup_field = 'slug'


@extend_schema(tags=['Channels / Sources'])
class TelegramChannelViewSet(viewsets.ModelViewSet):
    """
    Управление источниками (Telegram каналами) для парсинга.
    """
    queryset = TelegramChannel.objects.select_related('default_region', 'default_category')
    serializer_class = TelegramChannelSerializer

    @action(detail=True, methods=['post'], url_path='parse')
    def parse_now(self, request, pk=None):
        """
        Запустить парсинг конкретного канала немедленно.
        """
        channel = self.get_object()
        scraper = TelegramWebScraper()
        result = scraper.parse_channel(channel)
        return Response(result, status=status.HTTP_200_OK if result.get('success') else status.HTTP_400_BAD_REQUEST)
