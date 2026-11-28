from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="Слаг")
    icon = models.CharField(max_length=50, blank=True, default="🏷️", verbose_name="Иконка/Эмодзи")
    description = models.TextField(blank=True, verbose_name="Описание")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ['name']

    def __str__(self):
        return f"{self.icon} {self.name}" if self.icon else self.name


class Region(models.Model):
    name = models.CharField(max_length=100, verbose_name="Город / Регион")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="Слаг")
    country = models.CharField(max_length=100, blank=True, default="", verbose_name="Страна")

    class Meta:
        verbose_name = "Регион"
        verbose_name_plural = "Регионы"
        ordering = ['name']

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=100, verbose_name="Тег")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="Слаг")

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"
        ordering = ['name']

    def __str__(self):
        return f"#{self.name}"


class TelegramChannel(models.Model):
    title = models.CharField(max_length=200, verbose_name="Название канала")
    username = models.CharField(max_length=100, unique=True, verbose_name="Username (@channel)")
    url = models.URLField(blank=True, verbose_name="Ссылка на канал")
    default_region = models.ForeignKey(
        Region,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="channels",
        verbose_name="Регион по умолчанию"
    )
    default_category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="channels",
        verbose_name="Категория по умолчанию"
    )
    is_active = models.BooleanField(default=True, verbose_name="Активен для парсинга")
    last_parsed_id = models.IntegerField(default=0, verbose_name="ID последнего спарсенного поста")
    last_parsed_at = models.DateTimeField(null=True, blank=True, verbose_name="Время последнего парсинга")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Telegram канал"
        verbose_name_plural = "Telegram каналы"
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        # Normalize username (strip @ and whitespace)
        self.username = self.username.strip().lstrip('@')
        if not self.url:
            self.url = f"https://t.me/{self.username}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} (@{self.username})"


class Promotion(models.Model):
    title = models.CharField(max_length=255, verbose_name="Заголовок акции")
    raw_text = models.TextField(verbose_name="Исходный текст поста")
    clean_text = models.TextField(blank=True, default="", verbose_name="Очищенный текст / Описание")

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="promotions",
        verbose_name="Категория"
    )
    region = models.ForeignKey(
        Region,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="promotions",
        verbose_name="Регион"
    )
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name="promotions",
        verbose_name="Теги"
    )
    channel = models.ForeignKey(
        TelegramChannel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="promotions",
        verbose_name="Источник (канал)"
    )

    post_url = models.URLField(max_length=500, unique=True, verbose_name="Ссылка на пост")
    message_id = models.IntegerField(null=True, blank=True, verbose_name="ID сообщения")
    media_urls = models.JSONField(default=list, blank=True, verbose_name="Ссылки на медиа (фото)")

    discount_info = models.CharField(
        max_length=150,
        blank=True,
        default="",
        verbose_name="Информация о скидке / выгоде"
    )
    is_promo = models.BooleanField(
        default=True,
        verbose_name="Является ли акцией/новинкой"
    )

    published_at = models.DateTimeField(db_index=True, verbose_name="Дата публикации")
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="Срок действия до")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Добавлено в базу")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        verbose_name = "Акция"
        verbose_name_plural = "Акции"
        ordering = ['-published_at']
        indexes = [
            models.Index(fields=['-published_at']),
            models.Index(fields=['category', 'region']),
        ]

    def __str__(self):
        return f"{self.title} ({self.published_at.strftime('%Y-%m-%d') if self.published_at else ''})"
