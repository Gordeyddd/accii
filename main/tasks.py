import logging
from celery import shared_task
from main.models import TelegramChannel
from main.services.telegram_parser import TelegramWebScraper

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def parse_channel_task(self, channel_id: int):
    """
    Celery task to scrape one Telegram channel.
    """
    try:
        channel = TelegramChannel.objects.get(id=channel_id, is_active=True)
    except TelegramChannel.DoesNotExist:
        logger.warning(f"TelegramChannel with id {channel_id} not found or inactive.")
        return {"status": "skipped", "reason": "channel not found or inactive"}

    scraper = TelegramWebScraper()
    result = scraper.parse_channel(channel)
    logger.info(f"Parsed channel {channel.username}: created {result.get('created_count', 0)} new promos.")
    return result


@shared_task
def parse_all_active_channels_task():
    """
    Periodic task triggered by Celery Beat to update all active channels.
    """
    active_channels = TelegramChannel.objects.filter(is_active=True)
    results = []
    scraper = TelegramWebScraper()

    for channel in active_channels:
        try:
            res = scraper.parse_channel(channel)
            results.append(res)
        except Exception as e:
            logger.error(f"Error parsing channel {channel.username}: {e}")
            results.append({"channel": channel.username, "success": False, "error": str(e)})

    return {"processed_channels": len(results), "details": results}
