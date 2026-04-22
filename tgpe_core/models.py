from django.db import models
from tgpe_channels.models import Channel
import random

class EmojiConfig(models.Model):
    remove_emoji = models.BooleanField(default=True, verbose_name="Удалять эмодзи из заголовка и описания")
    
    class Meta:
        verbose_name = "Настройки эмодзи"
        verbose_name_plural = "Настройки эмодзи"
    
    def __str__(self):
        return f"Удалять эмодзи: {self.remove_emoji}"
    
    @classmethod
    def get_config(cls):
        config, _ = cls.objects.get_or_create(pk=1)
        return config

class StopWordsConfig(models.Model):
    words = models.TextField(blank=True, default="", verbose_name="Стоп-слова (через запятую)", help_text="Слова, при наличии которых пост будет пропущен. Пример: реклама, спам, конкурс")
    
    class Meta:
        verbose_name = "Настройки стоп-слов"
        verbose_name_plural = "Настройки стоп-слов"
    
    def __str__(self):
        return f"Стоп-слова: {self.words[:50]}"
    
    @classmethod
    def get_config(cls):
        config, _ = cls.objects.get_or_create(pk=1)
        return config
    
    def get_words_list(self):
        return [w.strip().lower() for w in self.words.split(',') if w.strip()]

class CallToAction(models.Model):
    channel = models.ForeignKey(Channel, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Канал (если не указан, призыв глобальный)")
    text = models.CharField(max_length=200, verbose_name="Текст призыва")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    
    class Meta:
        verbose_name = "Призыв к действию"
        verbose_name_plural = "Призывы к действию"
    
    def __str__(self):
        if self.channel:
            return f"{self.channel.username}: {self.text[:50]}"
        return f"Глобальный: {self.text[:50]}"
    
    @classmethod
    def get_random_for_channel(cls, channel):
        channel_actions = cls.objects.filter(channel=channel, is_active=True)
        if channel_actions.exists():
            return random.choice(channel_actions).text
        global_actions = cls.objects.filter(channel__isnull=True, is_active=True)
        if global_actions.exists():
            return random.choice(global_actions).text
        return None
