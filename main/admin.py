from django.contrib import admin
from django.utils.html import format_html
from main.models import Category, Region, Tag, TelegramChannel, Promotion
from main.services.telegram_parser import TelegramWebScraper


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'slug')


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'country')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'slug', 'country')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'slug')


@admin.register(TelegramChannel)
class TelegramChannelAdmin(admin.ModelAdmin):
    list_display = ('title', 'username', 'default_region', 'default_category', 'is_active', 'last_parsed_at')
    list_filter = ('is_active', 'default_region', 'default_category')
    search_fields = ('title', 'username')
    actions = ['trigger_parse_channels']

    @admin.action(description="⚡ Запустить парсинг выбранных каналов")
    def trigger_parse_channels(self, request, queryset):
        scraper = TelegramWebScraper()
        total_created = 0
        for channel in queryset:
            res = scraper.parse_channel(channel)
            total_created += res.get('created_count', 0)
        self.message_user(request, f"Парсинг завершен. Создано новых акций: {total_created}")


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'region', 'discount_info', 'is_promo', 'published_at', 'view_post_link')
    list_filter = ('is_promo', 'category', 'region', 'tags', 'published_at')
    search_fields = ('title', 'clean_text', 'raw_text')
    readonly_fields = ('created_at', 'updated_at', 'post_url_link')
    filter_horizontal = ('tags',)

    def view_post_link(self, obj):
        if obj.post_url:
            return format_html('<a href="{}" target="_blank">🔗 Пост</a>', obj.post_url)
        return "-"
    view_post_link.short_description = "Источник"

    def post_url_link(self, obj):
        if obj.post_url:
            return format_html('<a href="{}" target="_blank">{}</a>', obj.post_url, obj.post_url)
        return "-"
    post_url_link.short_description = "Ссылка на источник"
