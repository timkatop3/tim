from django.contrib import admin
from django.utils.html import format_html
from .models import Test, Question, AnswerOption, TestResult, TestAttempt, UserAnswer


# ─── Inlines ──────────────────────────────────────────────────────────────────

class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    extra = 2
    fields = ('text', 'is_correct', 'result', 'order')


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    fields = ('text', 'order')
    show_change_link = True


class TestResultInline(admin.TabularInline):
    model = TestResult
    extra = 1
    fields = ('title', 'description')


class UserAnswerInline(admin.TabularInline):
    model = UserAnswer
    extra = 0
    readonly_fields = ('question', 'selected_option', 'answered_at')
    can_delete = False


# ─── Model admins ─────────────────────────────────────────────────────────────

@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'owner', 'test_type_badge',
        'is_one_time', 'private',
        'question_count', 'attempt_count', 'created_at',
    )
    list_filter = ('test_type', 'is_one_time', 'private', 'created_at')
    search_fields = ('title', 'description', 'owner__username')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [TestResultInline, QuestionInline]
    date_hierarchy = 'created_at'

    @admin.display(description='Тип', ordering='test_type')
    def test_type_badge(self, obj):
        colors = {
            Test.TYPE_QUIZ: '#2563eb',
            Test.TYPE_PERSONALITY: '#7c3aed',
        }
        color = colors.get(obj.test_type, '#6b7280')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;font-size:12px">{}</span>',
            color, obj.get_test_type_display()
        )

    @admin.display(description='Вопросов')
    def question_count(self, obj):
        return obj.questions.count()

    @admin.display(description='Попыток')
    def attempt_count(self, obj):
        return obj.attempts.count()


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('short_text', 'test', 'order', 'option_count')
    list_filter = ('test',)
    search_fields = ('text', 'test__title')
    inlines = [AnswerOptionInline]

    @admin.display(description='Вопрос', ordering='text')
    def short_text(self, obj):
        return obj.text[:80]

    @admin.display(description='Вариантов')
    def option_count(self, obj):
        return obj.options.count()


@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    list_display = ('title', 'test')
    list_filter = ('test',)
    search_fields = ('title', 'test__title')


@admin.register(TestAttempt)
class TestAttemptAdmin(admin.ModelAdmin):
    list_display = (
        '__str__', 'test', 'ip_address',
        'score', 'final_result',
        'started_at', 'status_badge',
    )
    list_filter = ('test', 'completed_at')
    search_fields = ('user__username', 'test__title', 'ip_address', 'device_fingerprint')
    readonly_fields = (
        'started_at', 'completed_at',
        'ip_address', 'user_agent', 'device_fingerprint',
    )
    inlines = [UserAnswerInline]
    date_hierarchy = 'started_at'

    @admin.display(description='Статус')
    def status_badge(self, obj):
        if obj.completed_at:
            return format_html(
                '<span style="color:#16a34a;font-weight:600">✔ Завершён</span>'
            )
        return format_html(
            '<span style="color:#d97706;font-weight:600">… В процессе</span>'
        )
