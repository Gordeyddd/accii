import django_filters
from main.models import Promotion


class PromotionFilter(django_filters.FilterSet):
    # Filter by category slug or id
    category = django_filters.CharFilter(field_name='category__slug', lookup_expr='iexact')
    category_id = django_filters.NumberFilter(field_name='category__id')

    # Filter by region slug or id
    region = django_filters.CharFilter(field_name='region__slug', lookup_expr='iexact')
    region_id = django_filters.NumberFilter(field_name='region__id')

    # Filter by tag slug or name
    tag = django_filters.CharFilter(field_name='tags__slug', lookup_expr='iexact')

    # Filter by channel
    channel = django_filters.CharFilter(field_name='channel__username', lookup_expr='iexact')

    # Date ranges
    published_after = django_filters.DateTimeFilter(field_name='published_at', lookup_expr='gte')
    published_before = django_filters.DateTimeFilter(field_name='published_at', lookup_expr='lte')

    # Boolean filters
    is_promo = django_filters.BooleanFilter(field_name='is_promo')
    has_discount = django_filters.BooleanFilter(method='filter_has_discount')

    class Meta:
        model = Promotion
        fields = ['category', 'region', 'tag', 'is_promo']

    def filter_has_discount(self, queryset, name, value):
        if value:
            return queryset.exclude(discount_info__exact="")
        return queryset
