from django.contrib import admin
from .models import EmojiConfig, StopWordsConfig, CallToAction

@admin.register(EmojiConfig)
class EmojiConfigAdmin(admin.ModelAdmin):
    fields = ('remove_emoji',)
    def has_add_permission(self, request):
        return not EmojiConfig.objects.exists()

@admin.register(StopWordsConfig)
class StopWordsConfigAdmin(admin.ModelAdmin):
    fields = ('words',)
    def has_add_permission(self, request):
        return not StopWordsConfig.objects.exists()

@admin.register(CallToAction)
class CallToActionAdmin(admin.ModelAdmin):
    list_display = ('channel', 'text', 'is_active')
    list_filter = ('channel', 'is_active')
    search_fields = ('text',)
