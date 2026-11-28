from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from main.models import Category, Region, Tag, Promotion, TelegramChannel
from main.services.classifier import QwenPromoClassifier


class PromotionAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.category_food = Category.objects.create(name="Еда и напитки", slug="eda", icon="🍔")
        self.category_tech = Category.objects.create(name="Гаджеты", slug="gadgets", icon="💻")

        self.region_almaty = Region.objects.create(name="Алматы", slug="almaty", country="KZ")
        self.region_moscow = Region.objects.create(name="Москва", slug="moscow", country="RU")

        self.tag_discount = Tag.objects.create(name="скидка", slug="skidka")
        self.tag_new = Tag.objects.create(name="новое", slug="novoe")

        self.channel = TelegramChannel.objects.create(
            title="Тестовый канал",
            username="test_channel",
            default_region=self.region_almaty,
            default_category=self.category_food
        )

        self.promo1 = Promotion.objects.create(
            title="Скидка на бургеры 30%",
            raw_text="Скидка на бургеры 30% в Алматы!",
            clean_text="Бургеры по акции",
            category=self.category_food,
            region=self.region_almaty,
            channel=self.channel,
            post_url="https://t.me/test_channel/1",
            discount_info="-30%",
            is_promo=True,
            published_at="2026-11-20T10:00:00Z"
        )
        self.promo1.tags.add(self.tag_discount)

        self.promo2 = Promotion.objects.create(
            title="Скидка на ноутбуки",
            raw_text="Распродажа ноутбуков в Москве",
            clean_text="Ноутбуки со скидкой",
            category=self.category_tech,
            region=self.region_moscow,
            channel=self.channel,
            post_url="https://t.me/test_channel/2",
            discount_info="-15%",
            is_promo=True,
            published_at="2026-11-21T10:00:00Z"
        )
        self.promo2.tags.add(self.tag_discount, self.tag_new)

    def test_list_promotions(self):
        url = reverse('promotion-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)

    def test_filter_by_category(self):
        url = reverse('promotion-list')
        response = self.client.get(url, {'category': 'eda'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['title'], "Скидка на бургеры 30%")

    def test_filter_by_region(self):
        url = reverse('promotion-list')
        response = self.client.get(url, {'region': 'moscow'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['category']['slug'], 'gadgets')

    def test_filter_by_tag(self):
        url = reverse('promotion-list')
        response = self.client.get(url, {'tag': 'novoe'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_search(self):
        url = reverse('promotion-list')
        response = self.client.get(url, {'search': 'бургеры'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_categories_endpoint(self):
        url = reverse('category-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)


class ClassifierFallbackTestCase(TestCase):
    def test_rule_based_food_classification(self):
        classifier = QwenPromoClassifier()
        text = "Новая сочная шаурма на углях! Скидка 20% при покупке от 2 штук!"
        result = classifier.classify(text, default_region="Алматы")

        self.assertTrue(result['is_promo'])
        self.assertEqual(result['category'], 'еда')
        self.assertIn('скидка', result['tags'])
        self.assertEqual(result['region'], 'Алматы')
        self.assertIsNotNone(result['discount'])

    def test_rule_based_gadgets_classification(self):
        classifier = QwenPromoClassifier()
        text = "Распродажа игровых ПК и мониторов 144Hz. Скидки до 30%!"
        result = classifier.classify(text, default_region="Москва")

        self.assertTrue(result['is_promo'])
        self.assertEqual(result['category'], 'гаджеты')
        self.assertIn('скидка', result['tags'])
