from django.db import models

class Channel(models.Model):
    username = models.CharField(max_length=255, unique=True, verbose_name="Имя пользователя")
    parse_limit = models.IntegerField(default=50, verbose_name="Лимит постов за раз")
    title = models.CharField(max_length=255, blank=True, verbose_name="Название")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    last_parsed_at = models.DateTimeField(null=True, blank=True, verbose_name="Последний парсинг")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Канал"
        verbose_name_plural = "Каналы"

    def __str__(self):
        return self.username

class Post(models.Model):
    MEDIA_TYPES = (
        ('video', 'Видео'),
        ('image', 'Изображение'),
        ('none', 'Нет'),
    )
    channel = models.ForeignKey(Channel, on_delete=models.CASCADE, related_name='posts', verbose_name="Канал")
    telegram_post_id = models.CharField(max_length=500, unique=True, verbose_name="ID поста в Telegram")
    media_url = models.URLField(blank=True, null=True, max_length=2000, verbose_name="URL медиа")
    thumbnail_url = models.URLField(blank=True, null=True, max_length=2000, verbose_name="Миниатюра")
    title = models.TextField(blank=True, verbose_name="Заголовок")
    text = models.TextField(blank=True, verbose_name="Текст")
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPES, default='none', verbose_name="Тип медиа")
    post_link = models.URLField(verbose_name="Ссылка на пост")
    hashtags = models.TextField(blank=True, verbose_name="Хэштеги")
    created_at = models.DateTimeField(verbose_name="Дата публикации")

    class Meta:
        verbose_name = "Пост"
        verbose_name_plural = "Посты"

    def __str__(self):
        return f"{self.channel.username} - {self.telegram_post_id}"




    remove_emoji = models.BooleanField(default=True, verbose_name="Удалять эмодзи")
    call_to_action = models.CharField(max_length=200, blank=True, default="", verbose_name="Призыв к действию для канала")
