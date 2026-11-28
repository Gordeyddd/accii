import json
import logging
import re
from typing import Optional, Dict, Any, List
from django.conf import settings
import httpx

logger = logging.getLogger(__name__)


class QwenPromoClassifier:
    """
    Service for analyzing promo posts using Qwen3:8b via Ollama.
    Includes a fast, resilient rule-based fallback if the LLM is unreachable.
    """

    CATEGORIES = {
        'eda': 'Еда и напитки',
        'gadgets': 'Гаджеты и техника',
        'clothes': 'Одежда и обувь',
        'entertainment': 'Развлечения и отдых',
        'services': 'Услуги',
        'beauty': 'Красота и здоровье',
        'other': 'Другое',
    }

    SYSTEM_PROMPT = """Ты — интеллектуальный классификатор акций, скидок и новостей заведений.
Твоя задача — проанализировать текст рекламного или новостного поста из соцсетей/Telegram и вернуть СТРОГО валидный JSON-объект без лишних пояснений и markdown-блоков.

Категории:
- "еда" (рестораны, бургеры, пицца, кофе, доставка, новые шаурмичные, кафе, бары)
- "гаджеты" (электроника, телефоны, ПК, ноутбуки, комплектующие, консоли, бытовая техника)
- "одежда" (одежда, обувь, аксессуары, брендовые вещи)
- "развлечения" (кино, квесты, парки, концерты, события)
- "услуги" (автосервис, клининг, ремонт, курсы)
- "красота" (салоны красоты, барбершопы, косметика)
- "другое"

Теги (выбери подходящие из списка или аналогичные):
["акция", "скидка", "новое", "промокод", "1+1", "открытие", "подарок", "распродажа"]

Формат ответа JSON:
{
  "is_promo": true / false,
  "title": "Краткий цепляющий заголовок сути акции (до 8-10 слов)",
  "summary": "Краткая выжимка предложения без мусора и ссылок (1-3 предложения)",
  "category": "еда / гаджеты / одежда / развлечения / услуги / красота / другое",
  "region": "название города/региона если упоминается, иначе null",
  "tags": ["скидка", "акция"],
  "discount": "размер скидки (например '-20%', '1+1', 'до 50%') или null",
  "expires_at": "YYYY-MM-DD (если явно указана дата окончания) или null"
}
"""

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = base_url or getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
        self.model = model or getattr(settings, 'OLLAMA_MODEL', 'qwen3:8b')

    def classify(self, text: str, default_region: Optional[str] = None, default_category: Optional[str] = None) -> Dict[str, Any]:
        """
        Main entrypoint. Tries Ollama (Qwen) first; falls back to regex/rules if unavailable.
        """
        clean_input = text.strip()
        if not clean_input:
            return self._empty_result()

        try:
            result = self._call_ollama(clean_input)
            if result:
                # Fill defaults if Qwen didn't detect them
                if not result.get('region') and default_region:
                    result['region'] = default_region
                if (not result.get('category') or result.get('category') == 'другое') and default_category:
                    result['category'] = default_category
                return result
        except Exception as e:
            logger.warning(f"Ollama Qwen classification error: {e}. Falling back to rule-based classifier.")

        # Fallback to rules
        return self._rule_based_fallback(clean_input, default_region, default_category)

    def _call_ollama(self, text: str) -> Optional[Dict[str, Any]]:
        url = f"{self.base_url.rstrip('/')}/api/generate"
        payload = {
            "model": self.model,
            "system": self.SYSTEM_PROMPT,
            "prompt": f"Проанализируй следующий пост:\n\n{text[:2000]}",
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.1,
            }
        }

        with httpx.Client(timeout=15.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            raw_response = data.get('response', '')

            # Parse JSON from response
            cleaned_json = raw_response.strip()
            # Remove markdown backticks if any
            if cleaned_json.startswith("```json"):
                cleaned_json = cleaned_json[7:]
            if cleaned_json.startswith("```"):
                cleaned_json = cleaned_json[3:]
            if cleaned_json.endswith("```"):
                cleaned_json = cleaned_json[:-3]

            parsed = json.loads(cleaned_json.strip())
            return {
                "is_promo": bool(parsed.get("is_promo", True)),
                "title": str(parsed.get("title", "")).strip() or text[:60],
                "summary": str(parsed.get("summary", "")).strip(),
                "category": str(parsed.get("category", "другое")).strip().lower(),
                "region": parsed.get("region"),
                "tags": parsed.get("tags") or ["акция"],
                "discount": parsed.get("discount"),
                "expires_at": parsed.get("expires_at"),
            }

    def _rule_based_fallback(self, text: str, default_region: Optional[str] = None, default_category: Optional[str] = None) -> Dict[str, Any]:
        """
        Fast keyword and regex based classification when LLM is unavailable.
        """
        lower = text.lower()

        # Category detection
        category = default_category or "другое"
        if re.search(r'(бургер|пицц|шаурм|донер|кофе|ресторан|кафе|суши|ролл|ланч|завтрак|обед|ужин|блюд|еда|меню|кухн|напит)', lower):
            category = "еда"
        elif re.search(r'(пк|компьютер|ноутбук|видеокарт|смартфон|телефон|монитор|наушник|гаджет|процессор|apple|iphone|android|playstation|xbox|техник)', lower):
            category = "гаджеты"
        elif re.search(r'(одежд|обув|кроссовк|куртк|плать|футболк|вещ|джинс|коллекци|бренд|сумк)', lower):
            category = "одежда"
        elif re.search(r'(кино|билет|концерт|парк|квест|развлечен|стендап|шоу|театр)', lower):
            category = "развлечения"
        elif re.search(r'(стрижк|барбер|салон|маникюр|косметик|массаж|spa|спа|красот)', lower):
            category = "красота"

        # Tags detection
        tags = []
        if re.search(r'(скидк|discount|sale|-?\d+%)', lower):
            tags.append("скидка")
        if re.search(r'(акци|промо|выгод)', lower):
            tags.append("акция")
        if re.search(r'(нов\w+|открыт|новое место|новинк)', lower):
            tags.append("новое")
        if re.search(r'(промокод|код)', lower):
            tags.append("промокод")
        if re.search(r'(1\s*\+\s*1|2\s*\+\s*1)', lower):
            tags.append("1+1")
        if re.search(r'(бесплатн|free|подарок)', lower):
            tags.append("подарок")
        if not tags:
            tags = ["акция"]

        # Discount extraction (improved regex supporting Russian and symbols like %, 1+1)
        discount_match = re.search(r'(-\s*\d+\s*%|\d+\s*%\s*(?:скидк\w*)?|скидк\w*\s*(?:до\s*)?\d+\s*%|1\s*\+\s*1|2\s*\+\s*1)', lower)
        discount = discount_match.group(0).strip() if discount_match else None

        # Title: first meaningful line or 60 chars
        first_line = text.strip().split('\n')[0].strip()
        title = first_line[:100] if first_line else "Акция и специальное предложение"

        return {
            "is_promo": bool(tags or discount),
            "title": title,
            "summary": text[:200] + ("..." if len(text) > 200 else ""),
            "category": category,
            "region": default_region,
            "tags": tags,
            "discount": discount,
            "expires_at": None,
        }

    def _empty_result(self) -> Dict[str, Any]:
        return {
            "is_promo": False,
            "title": "",
            "summary": "",
            "category": "другое",
            "region": None,
            "tags": [],
            "discount": None,
            "expires_at": None,
        }
