from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from main.models import Category, Region, Tag, TelegramChannel, Promotion


class Command(BaseCommand):
    help = "Seed database with initial categories, regions, tags, sample channels, and demo promotions"

    def handle(self, *args, **options):
        self.stdout.write("Seeding categories...")
        categories_data = [
            {"name": "Еда и напитки", "slug": "eda", "icon": "🍔", "description": "Скидки в ресторанах, кафе, доставка, бургеры и пицца"},
            {"name": "Гаджеты и техника", "slug": "gadgets", "icon": "💻", "description": "Скидки на смартфоны, ноутбуки, комплектующие, ПК"},
            {"name": "Одежда и обувь", "slug": "clothes", "icon": "👟", "description": "Распродажи брендовой одежды и обуви"},
            {"name": "Развлечения", "slug": "entertainment", "icon": "🎟️", "description": "Билеты в кино, театры, концерты, квесты"},
            {"name": "Красота и здоровье", "slug": "beauty", "icon": "✨", "description": "Салоны красоты, барбершопы, косметика"},
            {"name": "Услуги", "slug": "services", "icon": "🛠️", "description": "Автосервисы, клининг, ремонт, курсы"},
        ]
        categories = {}
        for c_data in categories_data:
            cat, _ = Category.objects.get_or_create(slug=c_data["slug"], defaults=c_data)
            categories[c_data["slug"]] = cat

        self.stdout.write("Seeding regions...")
        regions_data = [
            {"name": "Алматы", "slug": "almaty", "country": "KZ"},
            {"name": "Астана", "slug": "astana", "country": "KZ"},
            {"name": "Москва", "slug": "moscow", "country": "RU"},
            {"name": "Санкт-Петербург", "slug": "spb", "country": "RU"},
            {"name": "Ташкент", "slug": "tashkent", "country": "UZ"},
        ]
        regions = {}
        for r_data in regions_data:
            reg, _ = Region.objects.get_or_create(slug=r_data["slug"], defaults=r_data)
            regions[r_data["slug"]] = reg

        self.stdout.write("Seeding tags...")
        tags_data = [
            {"name": "акция", "slug": "akciya"},
            {"name": "скидка", "slug": "skidka"},
            {"name": "новое", "slug": "novoe"},
            {"name": "1+1", "slug": "1-1"},
            {"name": "промокод", "slug": "promokod"},
            {"name": "подарок", "slug": "podarok"},
        ]
        tags = {}
        for t_data in tags_data:
            tag, _ = Tag.objects.get_or_create(slug=t_data["slug"], defaults=t_data)
            tags[t_data["slug"]] = tag

        self.stdout.write("Seeding sample Telegram channels...")
        channels_data = [
            {
                "title": "Скидки и акции Алматы",
                "username": "skidki_almaty_food",
                "default_region": regions["almaty"],
                "default_category": categories["eda"],
            },
            {
                "title": "Техно-Скидки & ПК железо",
                "username": "gadget_sales_hub",
                "default_region": regions["moscow"],
                "default_category": categories["gadgets"],
            },
        ]
        created_channels = []
        for ch_data in channels_data:
            channel, _ = TelegramChannel.objects.get_or_create(
                username=ch_data["username"],
                defaults=ch_data
            )
            created_channels.append(channel)

        self.stdout.write("Seeding demo promotions...")
        now = timezone.now()

        promotions_data = [
            {
                "title": "Скидка 40% на все комбо с бургерами до конца недели",
                "clean_text": "Скидка 40% на все бургеры и комбо-наборы при заказе через приложение или в заведении. Успейте попробовать фирменный чизбургер!",
                "raw_text": "🔥 Внимание, Алматы! Скидка 40% на все бургеры и комбо до конца недели! Заказывайте прямо сейчас!",
                "category": categories["eda"],
                "region": regions["almaty"],
                "tags_list": [tags["skidka"], tags["akciya"]],
                "channel": created_channels[0],
                "post_url": "https://t.me/skidki_almaty_food/101",
                "message_id": 101,
                "media_urls": ["https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=800"],
                "discount_info": "-40%",
                "published_at": now - timedelta(hours=2),
                "expires_at": now + timedelta(days=5),
            },
            {
                "title": "Открытие новой крафтовой шаурмичной 'Лаваш & Гриль'",
                "clean_text": "В центре открылась новая точка с авторской шаурмой на углях. Первым 100 гостям напиток в подарок при покупке любой шаурмы!",
                "raw_text": "🌯 Новое открытие в городе! Открылась шаурмичная 'Лаваш & Гриль'. Подарок первым 100 покупателям!",
                "category": categories["eda"],
                "region": regions["almaty"],
                "tags_list": [tags["novoe"], tags["podarok"]],
                "channel": created_channels[0],
                "post_url": "https://t.me/skidki_almaty_food/102",
                "message_id": 102,
                "media_urls": ["https://images.unsplash.com/photo-1626700051175-6818013e1d4f?w=800"],
                "discount_info": "Подарок",
                "published_at": now - timedelta(hours=5),
                "expires_at": now + timedelta(days=2),
            },
            {
                "title": "Распродажа игровых ПК и видеокарт RTX 4070 — скидки до 25%",
                "clean_text": "Глобальная распродажа комплектующих для ПК и готовых сборок. Скидка на топовые конфигурации на базе Intel Core i7 и RTX 4070.",
                "raw_text": "💻 Внимание геймерам Москвы! Распродажа топовых сборок ПК и видеокарт RTX 4070 со скидкой 25%. Количество ограничено!",
                "category": categories["gadgets"],
                "region": regions["moscow"],
                "tags_list": [tags["skidka"], tags["akciya"]],
                "channel": created_channels[1],
                "post_url": "https://t.me/gadget_sales_hub/201",
                "message_id": 201,
                "media_urls": ["https://images.unsplash.com/photo-1587202372775-e229f172b9d7?w=800"],
                "discount_info": "-25%",
                "published_at": now - timedelta(hours=1),
                "expires_at": now + timedelta(days=7),
            },
            {
                "title": "Акция 1+1 на пиццу 35см в Ташкенте",
                "clean_text": "При заказе любой пиццы 35 см вторая пицца 'Пепперони' в подарок по промокоду PIZZA2026.",
                "raw_text": "🍕 Акция 1+1 в Ташкенте! Закажи большую пиццу и забери вторую бесплатно по промокоду!",
                "category": categories["eda"],
                "region": regions["tashkent"],
                "tags_list": [tags["1-1"], tags["promokod"], tags["akciya"]],
                "channel": created_channels[0],
                "post_url": "https://t.me/skidki_almaty_food/103",
                "message_id": 103,
                "media_urls": ["https://images.unsplash.com/photo-1513104890138-7c749659a591?w=800"],
                "discount_info": "1+1",
                "published_at": now - timedelta(hours=8),
                "expires_at": now + timedelta(days=10),
            },
        ]

        for p_data in promotions_data:
            tags_to_add = p_data.pop("tags_list")
            promo, created = Promotion.objects.get_or_create(
                post_url=p_data["post_url"],
                defaults=p_data
            )
            if created:
                promo.tags.set(tags_to_add)

        self.stdout.write(self.style.SUCCESS("Successfully seeded initial database with categories, regions, tags and sample promotions!"))
