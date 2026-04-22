from django.contrib import admin
from django_celery_results.models import TaskResult, GroupResult

# Отключаем стандартную регистрацию
admin.site.unregister(TaskResult)
admin.site.unregister(GroupResult)

# Регистрируем заново с русскими названиями
@admin.register(TaskResult)
class TaskResultAdmin(admin.ModelAdmin):
    list_display = ('task_id', 'task_name', 'status', 'date_created')
    list_filter = ('status',)
    search_fields = ('task_id', 'task_name')
    verbose_name = "Результат задачи"
    verbose_name_plural = "Результаты задач"

@admin.register(GroupResult)
class GroupResultAdmin(admin.ModelAdmin):
    list_display = ('group_id', 'date_done')
    search_fields = ('group_id',)
    verbose_name = "Результат группы"
    verbose_name_plural = "Результаты групп"
