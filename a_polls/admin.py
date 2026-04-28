from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Count

from .models import (
    Poll, PollQuestion, PollOption,
    PollResponse, PollAnswer, PollAnswerOption,
)


class PollOptionInline(admin.TabularInline):
    model = PollOption
    extra = 2
    fields = ('text', 'order')


class PollQuestionInline(admin.StackedInline):
    model = PollQuestion
    extra = 1
    fields = ('text', 'question_type', 'required', 'order',
              'max_selections', 'scale_min', 'scale_max',
              'scale_min_label', 'scale_max_label')
    show_change_link = True


class PollAnswerOptionInline(admin.TabularInline):
    model = PollAnswerOption
    extra = 0
    readonly_fields = ('option',)
    can_delete = False


class PollAnswerInline(admin.TabularInline):
    model = PollAnswer
    extra = 0
    readonly_fields = ('question', 'text_value', 'numeric_value', 'skipped')
    can_delete = False
    show_change_link = True

@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'owner',
        'is_active_badge', 'results_public',
        'is_one_time', 'private',
        'question_count', 'response_count',
        'created_at',
    )
    list_filter = ('is_active', 'results_public', 'is_one_time', 'private', 'created_at')
    search_fields = ('title', 'description', 'owner__username')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [PollQuestionInline]
    date_hierarchy = 'created_at'
    save_on_top = True

    @admin.display(description='Активен', boolean=False, ordering='is_active')
    def is_active_badge(self, obj):
        if obj.is_active:
            return format_html(
                '<span style="color:#16a34a;font-weight:600">● Принимает ответы</span>'
            )
        return format_html(
            '<span style="color:#9ca3af;font-weight:600">○ Закрыт</span>'
        )

    @admin.display(description='Вопросов')
    def question_count(self, obj):
        return obj.questions.count()

    @admin.display(description='Ответов')
    def response_count(self, obj):
        return obj.responses.filter(completed_at__isnull=False).count()

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('owner').annotate(
            _q_count=Count('questions', distinct=True),
            _r_count=Count('responses', distinct=True),
        )


@admin.register(PollQuestion)
class PollQuestionAdmin(admin.ModelAdmin):
    list_display = ('short_text', 'poll', 'type_badge', 'required', 'order')
    list_filter = ('question_type', 'required', 'poll')
    search_fields = ('text', 'poll__title')
    inlines = [PollOptionInline]

    @admin.display(description='Вопрос', ordering='text')
    def short_text(self, obj):
        return obj.text[:80]

    @admin.display(description='Тип')
    def type_badge(self, obj):
        colors = {
            PollQuestion.TYPE_SINGLE:   '#3b82f6',
            PollQuestion.TYPE_MULTIPLE: '#8b5cf6',
            PollQuestion.TYPE_TEXT:     '#10b981',
            PollQuestion.TYPE_RATING:   '#f59e0b',
            PollQuestion.TYPE_SCALE:    '#ef4444',
        }
        color = colors.get(obj.question_type, '#6b7280')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;font-size:11px">{}</span>',
            color, obj.get_question_type_display()
        )



@admin.register(PollResponse)
class PollResponseAdmin(admin.ModelAdmin):
    list_display = (
        '__str__', 'poll', 'ip_address',
        'started_at', 'status_badge',
    )
    list_filter = ('poll', 'completed_at')
    search_fields = ('user__username', 'poll__title', 'ip_address', 'device_fingerprint')
    readonly_fields = (
        'poll', 'user', 'started_at', 'completed_at',
        'ip_address', 'user_agent', 'device_fingerprint',
        'current_question_index',
    )
    inlines = [PollAnswerInline]
    date_hierarchy = 'started_at'

    @admin.display(description='Статус')
    def status_badge(self, obj):
        if obj.completed_at:
            return format_html('<span style="color:#16a34a;font-weight:600">✔ Завершён</span>')
        return format_html('<span style="color:#d97706;font-weight:600">… В процессе</span>')


@admin.register(PollAnswer)
class PollAnswerAdmin(admin.ModelAdmin):
    list_display = ('question_short', 'response', 'answer_preview', 'skipped')
    list_filter  = ('skipped', 'question__question_type')
    search_fields = ('question__text', 'text_value')
    readonly_fields = ('response', 'question', 'text_value', 'numeric_value', 'skipped')
    inlines = [PollAnswerOptionInline]

    @admin.display(description='Вопрос')
    def question_short(self, obj):
        return obj.question.text[:60]

    @admin.display(description='Ответ')
    def answer_preview(self, obj):
        if obj.skipped:
            return '—'
        if obj.text_value:
            return obj.text_value[:60]
        if obj.numeric_value is not None:
            return str(obj.numeric_value)
        opts = obj.selected_options.all()
        if opts.exists():
            return ', '.join(o.option.text[:20] for o in opts[:3])
        return '—'
