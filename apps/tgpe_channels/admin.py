from django.contrib import admin
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponseRedirect
from .models import Channel, Post
from apps.core.tasks import parse_channel_task

@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    list_display = ('username', 'title', 'is_active', 'last_parsed_at', 'parse_limit')
    list_filter = ('is_active',)
    fields = ('username', 'title', 'is_active', 'parse_limit')
    actions = ['parse_selected_channels']

    def parse_selected_channels(self, request, queryset):
        count = 0
        for channel in queryset:
            parse_channel_task.delay(channel.id)
            count += 1
        self.message_user(request, f'Запущен парсинг для {count} канала(ов).', messages.SUCCESS)
    parse_selected_channels.short_description = "Запустить парсинг для выбранных каналов"

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('telegram_post_id', 'channel', 'media_type', 'created_at')
    list_filter = ('channel', 'media_type')
    actions = ['export_selected_posts_to_csv']

    def export_selected_posts_to_csv(self, request, queryset):
        ids = [str(obj.id) for obj in queryset]
        return HttpResponseRedirect(reverse('export_posts_csv') + f'?{"&".join([f"ids[]={id_}" for id_ in ids])}')
    export_selected_posts_to_csv.short_description = "Сгенерировать CSV для выбранных постов"
