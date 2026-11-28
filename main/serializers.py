from rest_framework import serializers
from main.models import Category, Region, Tag, TelegramChannel, Promotion


class CategorySerializer(serializers.ModelSerializer):
    promotions_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'icon', 'description', 'promotions_count']


class RegionSerializer(serializers.ModelSerializer):
    promotions_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Region
        fields = ['id', 'name', 'slug', 'country', 'promotions_count']


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug']


class TelegramChannelSerializer(serializers.ModelSerializer):
    default_region_name = serializers.CharField(source='default_region.name', read_only=True)
    default_category_name = serializers.CharField(source='default_category.name', read_only=True)

    class Meta:
        model = TelegramChannel
        fields = [
            'id', 'title', 'username', 'url',
            'default_region', 'default_region_name',
            'default_category', 'default_category_name',
            'is_active', 'last_parsed_id', 'last_parsed_at', 'created_at'
        ]


class PromotionListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    region = RegionSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    channel_title = serializers.CharField(source='channel.title', read_only=True)

    class Meta:
        model = Promotion
        fields = [
            'id',
            'title',
            'clean_text',
            'category',
            'region',
            'tags',
            'discount_info',
            'media_urls',
            'post_url',
            'channel_title',
            'is_promo',
            'published_at',
            'expires_at',
        ]


class PromotionDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    region = RegionSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    channel = TelegramChannelSerializer(read_only=True)

    class Meta:
        model = Promotion
        fields = [
            'id',
            'title',
            'clean_text',
            'raw_text',
            'category',
            'region',
            'tags',
            'discount_info',
            'media_urls',
            'post_url',
            'message_id',
            'channel',
            'is_promo',
            'published_at',
            'expires_at',
            'created_at',
            'updated_at',
        ]
