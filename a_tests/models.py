from django.db import models
from django.conf import settings
from django.utils import timezone
from collections import Counter


class Test(models.Model):
    TYPE_QUIZ = 'quiz'
    TYPE_PERSONALITY = 'personality'
    TYPE_CHOICES = (
        (TYPE_QUIZ, 'Тест с правильными ответами'),
        (TYPE_PERSONALITY, 'Тест на тип личности'),
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='owned_tests',
        verbose_name='Автор',
    )
    title = models.CharField('Название', max_length=255)
    description = models.TextField('Описание', blank=True, default='')
    test_type = models.CharField(
        'Тип', max_length=20,
        choices=TYPE_CHOICES,
        default=TYPE_QUIZ,
    )
    is_one_time = models.BooleanField('Одноразовый', default=False)
    private = models.BooleanField('Приватный', default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Тест'
        verbose_name_plural = 'Тесты'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def is_blocked_for_fingerprint(self, fingerprint: str) -> bool:
        """
        Возвращает True, если тест одноразовый и данное устройство
        уже завершало его хотя бы раз.
        """
        if not self.is_one_time or not fingerprint:
            return False
        return TestAttempt.objects.filter(
            test=self,
            device_fingerprint=fingerprint,
            completed_at__isnull=False,
        ).exists()


class Question(models.Model):
    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name='questions',
    )
    text = models.TextField('Текст вопроса')
    order = models.PositiveIntegerField('Порядок', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'

    def __str__(self):
        return self.text[:80]


class TestResult(models.Model):
    """Возможный итоговый результат (для обоих типов тестов)."""
    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name='results',
    )
    title = models.CharField('Название', max_length=255)
    description = models.TextField('Описание', blank=True, default='')

    class Meta:
        verbose_name = 'Вариант результата'
        verbose_name_plural = 'Варианты результатов'

    def __str__(self):
        return f'{self.test.title} → {self.title}'


class AnswerOption(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options',
    )
    text = models.CharField('Текст', max_length=500)
    # Для TYPE_QUIZ: помечаем правильные варианты
    is_correct = models.BooleanField('Правильный', default=False)
    # Для TYPE_PERSONALITY: к какому результату ведёт этот вариант
    result = models.ForeignKey(
        TestResult,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='answer_options',
    )
    order = models.PositiveIntegerField('Порядок', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Вариант ответа'
        verbose_name_plural = 'Варианты ответов'

    def __str__(self):
        return self.text[:80]


class TestAttempt(models.Model):
    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name='attempts',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='test_attempts',
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    # Данные для идентификации устройства
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    device_fingerprint = models.CharField(
        max_length=128, blank=True, default='', db_index=True,
    )

    # Состояние прохождения
    current_question_index = models.PositiveIntegerField(default=0)
    score = models.PositiveIntegerField(null=True, blank=True)
    final_result = models.ForeignKey(
        TestResult,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='attempts',
    )

    class Meta:
        verbose_name = 'Попытка'
        verbose_name_plural = 'Попытки'
        ordering = ['-started_at']

    def get_current_question(self):
        """Возвращает текущий вопрос БЕЗ изменения индекса."""
        questions = list(self.test.questions.all())
        if self.current_question_index < len(questions):
            return questions[self.current_question_index]
        return None

    def advance(self):
        """Переходит к следующему вопросу."""
        self.current_question_index += 1
        self.save(update_fields=['current_question_index'])

    def calculate_final_result(self):
        """Подсчитывает итог и помечает попытку завершённой."""
        answers = self.answers.select_related('selected_option__result').all()

        if self.test.test_type == Test.TYPE_QUIZ:
            self.score = sum(
                1 for a in answers if a.selected_option.is_correct
            )

        elif self.test.test_type == Test.TYPE_PERSONALITY:
            result_ids = [
                a.selected_option.result_id
                for a in answers
                if a.selected_option.result_id
            ]
            if result_ids:
                most_common_id, _ = Counter(result_ids).most_common(1)[0]
                try:
                    self.final_result = TestResult.objects.get(id=most_common_id)
                except TestResult.DoesNotExist:
                    pass

        self.completed_at = timezone.now()
        self.save(update_fields=['score', 'final_result_id', 'completed_at'])

    def __str__(self):
        user_label = self.user.username if self.user else 'Аноним'
        return f'{user_label} → {self.test.title}'


class UserAnswer(models.Model):
    attempt = models.ForeignKey(
        TestAttempt,
        on_delete=models.CASCADE,
        related_name='answers',
    )
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(AnswerOption, on_delete=models.CASCADE)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'question'],
                name='unique_answer_per_attempt',
            )
        ]
        verbose_name = 'Ответ'
        verbose_name_plural = 'Ответы'

    def __str__(self):
        return f'{self.question.text[:30]} → {self.selected_option.text[:30]}'
