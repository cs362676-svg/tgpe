from django.db import models
from tgpe_channels.models import Channel

class LogEntry(models.Model):
    LEVELS = (
        ('INFO', 'Инфо'),
        ('WARNING', 'Предупреждение'),
        ('ERROR', 'Ошибка'),
    )
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Время")
    channel = models.ForeignKey(Channel, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Канал")
    level = models.CharField(max_length=10, choices=LEVELS, default='INFO', verbose_name="Уровень")
    message = models.TextField(verbose_name="Сообщение")

    class Meta:
        verbose_name = "Запись лога"
        verbose_name_plural = "Логи"

    def __str__(self):
        return f"[{self.timestamp}] {self.level}: {self.message[:50]}"
