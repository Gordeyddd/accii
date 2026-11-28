import logging
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup
from django.utils import timezone
from django.utils.text import slugify

from main.models import TelegramChannel, Promotion, Category, Region, Tag
from main.services.classifier import QwenPromoClassifier

logger = logging.getLogger(__name__)


class TelegramWebScraper:
    """
    Scrapes public Telegram channels using the official web preview endpoint:
    https://t.me/s/<channel_username>
    Requires no Telegram credentials or API keys.
    """

    HEADERS = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/124.0.0.0 Safari/537.36'
        ),
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
    }

    def __init__(self, classifier: Optional[QwenPromoClassifier] = None):
        self.classifier = classifier or QwenPromoClassifier()

    def parse_channel(self, channel: TelegramChannel, limit: int = 15) -> Dict[str, Any]:
        """
        Parses recent posts from a Telegram channel, classifies with Qwen, and saves to database.
        """
        username = channel.username.strip().lstrip('@')
        url = f"https://t.me/s/{username}"

        try:
            response = requests.get(url, headers=self.HEADERS, timeout=15)
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Failed to fetch Telegram channel {username}: {e}")
            return {
                "success": False,
                "error": str(e),
                "channel": username,
                "created_count": 0
            }

        soup = BeautifulSoup(response.text, 'html.parser')
        message_elements = soup.find_all('div', class_='tgme_widget_message')

        parsed_count = 0
        created_count = 0

        # Process messages (newest are usually at the bottom, so we can reverse or take last `limit`)
        target_elements = message_elements[-limit:]

        for msg in target_elements:
            data_post = msg.get('data-post')  # e.g., "username/123"
            if not data_post or '/' not in data_post:
                continue

            try:
                msg_id = int(data_post.split('/')[-1])
            except ValueError:
                continue

            post_url = f"https://t.me/{data_post}"

            # Skip if already in database
            if Promotion.objects.filter(post_url=post_url).exists():
                continue

            # Extract post text
            text_elem = msg.find('div', class_='tgme_widget_message_text')
            raw_text = text_elem.get_text(separator="\n").strip() if text_elem else ""

            # Extract media images (background-image: url('...'))
            media_urls = []
            photo_wraps = msg.find_all('a', class_='tgme_widget_message_photo_wrap')
            for photo in photo_wraps:
                style = photo.get('style', '')
                match = re.search(r"background-image:\s*url\(['\"]?(.*?)['\"]?\)", style)
                if match:
                    media_urls.append(match.group(1))

            # If post has no text and no photos, skip
            if not raw_text and not media_urls:
                continue

            # Extract date
            time_elem = msg.find('time')
            if time_elem and time_elem.get('datetime'):
                try:
                    published_at = datetime.fromisoformat(time_elem['datetime'].replace('Z', '+00:00'))
                except ValueError:
                    published_at = timezone.now()
            else:
                published_at = timezone.now()

            # Classify using Qwen / rules
            default_region_name = channel.default_region.name if channel.default_region else None
            default_cat_name = channel.default_category.name if channel.default_category else None

            classification = self.classifier.classify(
                text=raw_text or f"Акция от канала {channel.title}",
                default_region=default_region_name,
                default_category=default_cat_name
            )

            # Resolve Category
            category_obj = self._resolve_category(classification.get('category'), channel.default_category)

            # Resolve Region
            region_obj = self._resolve_region(classification.get('region'), channel.default_region)

            # Resolve tags
            tag_objs = self._resolve_tags(classification.get('tags', []))

            # Resolve expires_at
            expires_at = None
            if classification.get('expires_at'):
                try:
                    expires_at = datetime.strptime(classification['expires_at'], '%Y-%m-%d')
                except ValueError:
                    pass

            title = classification.get('title') or raw_text.split('\n')[0][:100] or f"Акция в {channel.title}"

            # Create Promotion
            promo = Promotion.objects.create(
                title=title[:255],
                raw_text=raw_text,
                clean_text=classification.get('summary', ''),
                category=category_obj,
                region=region_obj,
                channel=channel,
                post_url=post_url,
                message_id=msg_id,
                media_urls=media_urls,
                discount_info=classification.get('discount') or "",
                is_promo=classification.get('is_promo', True),
                published_at=published_at,
                expires_at=expires_at,
            )

            if tag_objs:
                promo.tags.set(tag_objs)

            created_count += 1
            parsed_count += 1

            if msg_id > channel.last_parsed_id:
                channel.last_parsed_id = msg_id

        channel.last_parsed_at = timezone.now()
        channel.save(update_fields=['last_parsed_id', 'last_parsed_at'])

        return {
            "success": True,
            "channel": username,
            "parsed_messages": len(target_elements),
            "created_count": created_count,
        }

    def _resolve_category(self, cat_name: Optional[str], default_cat: Optional[Category]) -> Optional[Category]:
        if not cat_name:
            return default_cat

        cat_clean = cat_name.strip().lower()
        mapping = {
            'еда': ('Еда и напитки', 'eda', '🍔'),
            'еда и напитки': ('Еда и напитки', 'eda', '🍔'),
            'гаджеты': ('Гаджеты и техника', 'gadgets', '💻'),
            'техника': ('Гаджеты и техника', 'gadgets', '💻'),
            'одежда': ('Одежда и обувь', 'clothes', '👟'),
            'одежда и обувь': ('Одежда и обувь', 'clothes', '👟'),
            'развлечения': ('Развлечения и отдых', 'entertainment', '🎟️'),
            'услуги': ('Услуги', 'services', '🛠️'),
            'красота': ('Красота и здоровье', 'beauty', '✨'),
            'другое': ('Другое', 'other', '🏷️'),
        }

        matched = mapping.get(cat_clean)
        if matched:
            name, slug, icon = matched
            cat, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'icon': icon}
            )
            return cat

        if default_cat:
            return default_cat

        # Otherwise create or get by slugified name
        slug = slugify(cat_clean, allow_unicode=True) or 'other'
        cat, _ = Category.objects.get_or_create(
            slug=slug,
            defaults={'name': cat_name.capitalize(), 'icon': '🏷️'}
        )
        return cat

    def _resolve_region(self, region_name: Optional[str], default_region: Optional[Region]) -> Optional[Region]:
        if not region_name:
            return default_region

        name_clean = region_name.strip().title()
        slug = slugify(name_clean, allow_unicode=True)
        if not slug:
            return default_region

        region, _ = Region.objects.get_or_create(
            slug=slug,
            defaults={'name': name_clean}
        )
        return region

    def _resolve_tags(self, tag_names: List[str]) -> List[Tag]:
        tag_objs = []
        for tag_str in tag_names:
            clean = tag_str.strip().lower().lstrip('#')
            if not clean:
                continue
            slug = slugify(clean, allow_unicode=True) or clean
            tag_obj, _ = Tag.objects.get_or_create(
                slug=slug,
                defaults={'name': clean}
            )
            tag_objs.append(tag_obj)
        return tag_objs
