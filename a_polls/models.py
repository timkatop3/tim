from django.db import models
from django.conf import settings
from django.utils import timezone
from django.db.models import Count, Avg


class Poll(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='owned_polls',
        verbose_name='Автор',
    )
    title = models.CharField('Название', max_length=255)
    description = models.TextField('Описание', blank=True, default='')
    is_one_time = models.BooleanField('Одноразовый', default=False)
    private = models.BooleanField('Приватный', default=False)
    results_public = models.BooleanField('Результаты публичны', default=True)
    is_active = models.BooleanField('Принимает ответы', default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Опрос'
        verbose_name_plural = 'Опросы'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def is_blocked_for_fingerprint(self, fingerprint: str) -> bool:
        if not self.is_one_time or not fingerprint:
            return False
        return PollResponse.objects.filter(
            poll=self,
            device_fingerprint=fingerprint,
            completed_at__isnull=False,
        ).exists()

    def total_responses(self):
        return self.responses.filter(completed_at__isnull=False).count()

    def total_started(self):
        return self.responses.count()


class PollQuestion(models.Model):
    TYPE_SINGLE   = 'single'    
    TYPE_MULTIPLE = 'multiple'  
    TYPE_TEXT     = 'text'      
    TYPE_RATING   = 'rating'    
    TYPE_SCALE    = 'scale'    

    TYPE_CHOICES = (
        (TYPE_SINGLE,   'Один вариант'),
        (TYPE_MULTIPLE, 'Несколько вариантов'),
        (TYPE_TEXT,     'Свободный текст'),
        (TYPE_RATING,   'Оценка звёздами (1–5)'),
        (TYPE_SCALE,    'Числовая шкала'),
    )

    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField('Текст вопроса')
    question_type = models.CharField(
        'Тип', max_length=20, choices=TYPE_CHOICES, default=TYPE_SINGLE,
    )
    required = models.BooleanField('Обязательный', default=True)
    order = models.PositiveIntegerField('Порядок', default=0)

    max_selections = models.PositiveIntegerField(
        'Макс. вариантов (для множественного)', null=True, blank=True,
    )

    scale_min = models.SmallIntegerField('Минимум шкалы', default=1)
    scale_max = models.SmallIntegerField('Максимум шкалы', default=10)
    scale_min_label = models.CharField('Подпись мин.', max_length=80, blank=True, default='')
    scale_max_label = models.CharField('Подпись макс.', max_length=80, blank=True, default='')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Вопрос опроса'
        verbose_name_plural = 'Вопросы опроса'

    def __str__(self):
        return self.text[:80]


class PollOption(models.Model):
    question = models.ForeignKey(PollQuestion, on_delete=models.CASCADE, related_name='options')
    text = models.CharField('Текст', max_length=500)
    order = models.PositiveIntegerField('Порядок', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Вариант'
        verbose_name_plural = 'Варианты'

    def __str__(self):
        return self.text[:80]


class PollResponse(models.Model):

    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='responses')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='poll_responses',
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    device_fingerprint = models.CharField(
        max_length=128, blank=True, default='', db_index=True,
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    current_question_index = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'Ответ (сессия)'
        verbose_name_plural = 'Ответы (сессии)'
        ordering = ['-started_at']

    def __str__(self):
        u = self.user.username if self.user else 'Аноним'
        return f'{u} → {self.poll.title}'

    def get_current_question(self):
        questions = list(self.poll.questions.all())
        if self.current_question_index < len(questions):
            return questions[self.current_question_index]
        return None

    def advance(self):
        self.current_question_index += 1
        self.save(update_fields=['current_question_index'])

    def mark_complete(self):
        self.completed_at = timezone.now()
        self.save(update_fields=['completed_at'])


class PollAnswer(models.Model):

    response = models.ForeignKey(PollResponse, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(PollQuestion, on_delete=models.CASCADE, related_name='answers')
    text_value = models.TextField('Текст ответа', blank=True, default='')
    numeric_value = models.FloatField('Числовой ответ', null=True, blank=True)
    # Выбранные варианты хранятся через PollAnswerOption
    skipped = models.BooleanField('Пропущен', default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['response', 'question'],
                name='unique_poll_answer_per_response',
            )
        ]
        verbose_name = 'Ответ на вопрос'
        verbose_name_plural = 'Ответы на вопросы'

    def __str__(self):
        return f'{self.question.text[:40]} → {self.response}'


class PollAnswerOption(models.Model):
    answer = models.ForeignKey(PollAnswer, on_delete=models.CASCADE, related_name='selected_options')
    option = models.ForeignKey(PollOption, on_delete=models.CASCADE, related_name='selected_in')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['answer', 'option'],
                name='unique_option_per_answer',
            )
        ]
        verbose_name = 'Выбранный вариант'
        verbose_name_plural = 'Выбранные варианты'

    def __str__(self):
        return str(self.option)


# ─── Analytics helpers ────────────────────────────────────────────────────────

def get_poll_stats(poll: Poll) -> dict:
    
    total_complete = poll.responses.filter(completed_at__isnull=False).count()
    total_started  = poll.responses.count()
    completion_rate = round(total_complete / total_started * 100, 1) if total_started else 0

    questions_stats = []
    for q in poll.questions.prefetch_related('options').all():
        stat = {
            'question': q,
            'total_answers': 0,
            'options': [],
            'text_answers': [],
            'avg': None,
            'distribution': {},
            'scale_range': None,
        }

        if q.question_type in (PollQuestion.TYPE_SINGLE, PollQuestion.TYPE_MULTIPLE):
           
            total_resp = PollAnswer.objects.filter(question=q, skipped=False).count()
            stat['total_answers'] = total_resp

            options_data = []
            max_count = 0
            for opt in q.options.all():
                cnt = PollAnswerOption.objects.filter(
                    answer__question=q,
                    answer__skipped=False,
                    option=opt,
                ).count()
                options_data.append({'option': opt, 'count': cnt, 'pct': 0})
                if cnt > max_count:
                    max_count = cnt

            
            for od in options_data:
                od['pct'] = round(od['count'] / total_resp * 100, 1) if total_resp else 0
            stat['options'] = options_data
            stat['max_count'] = max_count

        elif q.question_type == PollQuestion.TYPE_TEXT:
            qs = (
                PollAnswer.objects
                .filter(question=q, skipped=False)
                .exclude(text_value='')
                .values_list('text_value', flat=True)
                .order_by('-id')[:100]
            )
            stat['text_answers'] = list(qs)
            stat['total_answers'] = PollAnswer.objects.filter(
                question=q, skipped=False,
            ).exclude(text_value='').count()

        elif q.question_type == PollQuestion.TYPE_RATING:
            qs = PollAnswer.objects.filter(question=q, skipped=False, numeric_value__isnull=False)
            stat['total_answers'] = qs.count()
            agg = qs.aggregate(avg=Avg('numeric_value'))
            stat['avg'] = round(agg['avg'], 2) if agg['avg'] is not None else None

            dist = {i: 0 for i in range(1, 6)}
            for row in qs.values('numeric_value').annotate(c=Count('id')):
                key = int(row['numeric_value'])
                if key in dist:
                    dist[key] = row['c']
            stat['distribution'] = dist

        elif q.question_type == PollQuestion.TYPE_SCALE:
            qs = PollAnswer.objects.filter(question=q, skipped=False, numeric_value__isnull=False)
            stat['total_answers'] = qs.count()
            agg = qs.aggregate(avg=Avg('numeric_value'))
            stat['avg'] = round(agg['avg'], 2) if agg['avg'] is not None else None

            dist = {i: 0 for i in range(q.scale_min, q.scale_max + 1)}
            for row in qs.values('numeric_value').annotate(c=Count('id')):
                key = int(row['numeric_value'])
                if key in dist:
                    dist[key] = row['c']
            stat['distribution'] = dist
            stat['scale_range'] = range(q.scale_min, q.scale_max + 1)

        questions_stats.append(stat)

    return {
        'total_complete': total_complete,
        'total_started': total_started,
        'completion_rate': completion_rate,
        'questions': questions_stats,
    }
