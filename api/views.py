from django.shortcuts import render

# Create your views here.
from rest_framework import viewsets, permissions
from .serializers import TestSerializer, TestAttemptSerializer
from a_tests.models import Test, TestAttempt, UserAnswer, AnswerOption
from a_user.backends import EmailAuthBackend
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.db import transaction
import json

class TestViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Test.objects.filter(private=False).order_by('-created_at')
    serializer_class = TestSerializer
    permission_classes = [permissions.AllowAny]  # публичные тесты без входа

class MyAttemptsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TestAttemptSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return TestAttempt.objects.filter(user=self.request.user).order_by('-completed_at')
    

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db.models import Count
from a_user.models import CustomUser
from a_tests.models import Test, TestAttempt
import logging

logger = logging.getLogger(__name__)

@api_view(['GET'])
@permission_classes([AllowAny])
def stats_view(request):
    """Возвращает общую статистику для главной страницы"""
    return Response({
        'users': CustomUser.objects.count(),
        'tests': Test.objects.filter(private=False).count(),
        'completions': TestAttempt.objects.filter(completed_at__isnull=False).count(),
    })

@api_view(['GET'])
@permission_classes([AllowAny])
def popular_tests_view(request):
    """Возвращает топ популярных тестов"""
    limit = int(request.query_params.get('limit', 5))
    tests = Test.objects.filter(
        private=False,
        # published=True  # если есть такое поле
    ).annotate(
        attempts_count=Count('attempts')
    ).order_by('-attempts_count')[:limit]
    
    # Простой сериализатор "на лету"
    data = []
    for test in tests:
        data.append({
            'id': test.id,
            # 'slug': test.slug,
            'title': test.title,
            'description': test.description,
            # 'duration_minutes': test.duration_minutes,
            'attempts_count': test.attempts_count,
            # 'cover_image': test.cover_image.url if test.cover_image else None,
            # 'category': {'name': test.category.name} if hasattr(test, 'category') and test.category else None,
        })
    
    return Response(data)

from rest_framework_simplejwt.tokens import RefreshToken

@api_view(['POST'])
@permission_classes([AllowAny])
def login_api_view(request):
    email    = request.data.get('email', '').strip()
    password = request.data.get('password', '')

    if not email or not password:
        return Response({'error': 'Введите email и пароль'}, status=400)

    backend = EmailAuthBackend()
    user = backend.authenticate(request, username=email, password=password)

    if user is None:
        return Response({'error': 'Неверный email или пароль'}, status=400)
    if not user.is_active:
        return Response({'error': 'Аккаунт деактивирован'}, status=400)

    refresh = RefreshToken.for_user(user)

    response = Response({
        'access': str(refresh.access_token),
        'user': {'id': user.id, 'email': user.email}
    })
    # Refresh token — HttpOnly кука, JS не видит
    response.set_cookie(
        'refresh_token', str(refresh),
        httponly=True,
        secure=False,   # True на продакшене (HTTPS)
        samesite='Lax',
        max_age=30 * 24 * 60 * 60
    )
    return response


@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_api_view(request):
    token = request.COOKIES.get('refresh_token')
    if not token:
        return Response({'error': 'Нет токена'}, status=401)
    try:
        refresh = RefreshToken(token)
        return Response({'access': str(refresh.access_token)})
    except Exception:
        return Response({'error': 'Токен истёк, войдите снова'}, status=401)


@api_view(['POST'])
@permission_classes([AllowAny])
def logout_api_view(request):
    response = Response({'success': True})
    response.delete_cookie('refresh_token')
    return response

from a_tests.models import Test, TestAttempt
from a_polls.models import Poll, PollResponse

@api_view(['GET'])
def profile_api_view(request):
    user = request.user
    
    try:
        profile = user.traveluserprofile
        profile_data = {
            'aboutMe': profile.aboutMe,
            'age':     profile.age,
            'gender':  profile.get_gender_display() if profile.gender else None,
        }
    except Exception:
        profile_data = {'aboutMe': None, 'age': None, 'gender': None}

    def serialize_test(t):
        return {
            'id':        t.id,
            # 'slug':      t.slug,
            'title':     t.title,
            'test_type': t.get_test_type_display(),
            'created_at': t.created_at.strftime('%d.%m.%Y'),
        }

    def serialize_poll(p):
        return {
            'id':              p.id,
            'title':           p.title,
            'is_active':       p.is_active,
            'total_responses': p.total_responses,
        }

    def serialize_attempt(a):
        return {
            'id':    a.id,
            'test':  {'title': a.test.title, 'id': a.test.id},
            'score': a.score,
            'final_result': a.final_result.title if a.final_result else None,
            'completed_at': a.completed_at.strftime('%d.%m.%Y, %H:%M'),
        }

    def serialize_poll_response(r):
        return {
            'id':   r.id,
            'poll': {
                'title':          r.poll.title,
                'results_public': r.poll.results_public,
            },
            'completed_at': r.completed_at.strftime('%d.%m.%Y, %H:%M'),
        }

    stats = {
        'created_tests':   Test.objects.filter(owner=user).count(),
        'completed_tests': TestAttempt.objects.filter(user=user, completed_at__isnull=False).count(),
        'created_polls':   Poll.objects.filter(owner=user).count(),
        'completed_polls': PollResponse.objects.filter(user=user, completed_at__isnull=False).count(),
    }

    return Response({
        'user': {
            'id':       user.id,
            'email':    user.email,
            'is_staff': user.is_staff,
        },
        'profile':         profile_data,
        'stats':           stats,
        'created_tests':   [serialize_test(t) for t in
                            Test.objects.filter(owner=user).order_by('-created_at')[:9]],
        'created_polls':   [serialize_poll(p) for p in
                            Poll.objects.filter(owner=user).order_by('-created_at')[:9]],
        'completed_tests': [serialize_attempt(a) for a in
                            TestAttempt.objects.filter(user=user, completed_at__isnull=False)
                            .select_related('test', 'final_result').order_by('-completed_at')[:9]],
        'completed_polls': [serialize_poll_response(r) for r in
                            PollResponse.objects.filter(user=user, completed_at__isnull=False)
                            .select_related('poll').order_by('-completed_at')[:9]],
    })

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

@api_view(['POST'])
@permission_classes([AllowAny])
def register_api_view(request):
    """POST /api/auth/register/ — { email, password1, password2 }"""
    email     = request.data.get('email', '').strip().lower()
    password1 = request.data.get('password1', '')
    password2 = request.data.get('password2', '')

    UserModel = get_user_model()
    errors = {}

    # Валидация email
    if not email:
        errors['email'] = 'Введите email'
    elif UserModel.objects.filter(email__iexact=email).exists():
        errors['email'] = 'Пользователь с таким email уже существует'

    # Валидация паролей
    if not password1:
        errors['password1'] = 'Введите пароль'
    elif password1 != password2:
        errors['password2'] = 'Пароли не совпадают'
    else:
        try:
            validate_password(password1)
        except DjangoValidationError as e:
            errors['password1'] = e.messages[0]

    if errors:
        return Response({'errors': errors}, status=400)

    # Создаём пользователя
    user = UserModel.objects.create_user(email=email, password=password1)

    # Сразу выдаём токены — как Django делает login() после регистрации
    refresh = RefreshToken.for_user(user)
    response = Response({
        'access': str(refresh.access_token),
        'user': {'id': user.id, 'email': user.email}
    }, status=201)
    response.set_cookie(
        'refresh_token', str(refresh),
        httponly=True, secure=False, samesite='Lax',
        max_age=30 * 24 * 60 * 60
    )
    return response

def _get_client_ip(request) -> str:
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '')


def _parse_json(request):
    """Безопасно десериализует тело запроса. Возвращает (data, error)."""
    try:
        return json.loads(request.body), None
    except (json.JSONDecodeError, ValueError):
        return None, JsonResponse({'error': 'Некорректный формат данных.'}, status=400)


def _question_payload(question):
    return {
        'id': question.id,
        'text': question.text,
        'options': list(question.options.values('id', 'text')),
    }

@never_cache
@require_POST
def api_start(request, test_id):
    """
    Создаёт новую попытку или подхватывает незавершённую (по fingerprint).
    Возвращает первый/текущий вопрос и attempt_id, который фронтенд
    должен хранить и передавать в api_answer.
    """
    test = get_object_or_404(Test, id=test_id, private=False)

    data, err = _parse_json(request)
    if err:
        return err

    fingerprint = str(data.get('fingerprint', '')).strip()[:128]

    if test.is_blocked_for_fingerprint(fingerprint):
        return JsonResponse(
            {'error': 'Этот тест можно пройти только один раз с вашего устройства.'},
            status=403,
        )

    total = test.questions.count()
    if total == 0:
        return JsonResponse({'error': 'В тесте пока нет вопросов.'}, status=400)

    with transaction.atomic():
        attempt = None
        if fingerprint:
            attempt = (
                TestAttempt.objects
                .select_for_update()
                .filter(test=test, device_fingerprint=fingerprint, completed_at__isnull=True)
                .first()
            )

        if not attempt:
            attempt = TestAttempt.objects.create(
                test=test,
                user=request.user if request.user.is_authenticated else None,
                ip_address=_get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                device_fingerprint=fingerprint,
            )

    request.session[f'attempt_{test_id}'] = attempt.id

    question = attempt.get_current_question()
    return JsonResponse({
        'attempt_id': attempt.id,
        'question': _question_payload(question),
        'progress': round((attempt.current_question_index / total) * 100),
        'current': attempt.current_question_index + 1,
        'total': total,
    })


@never_cache
@require_POST
def api_answer(request, test_id):
    """
    Принимает ответ на текущий вопрос.
    Возвращает следующий вопрос либо финальный результат.
    """
    test = get_object_or_404(Test, id=test_id, private=False)

    data, err = _parse_json(request)
    if err:
        return err

    fingerprint = str(data.get('fingerprint', '')).strip()[:128]
    option_id = data.get('option_id')
    attempt_id = data.get('attempt_id')

    if not option_id:
        return JsonResponse({'error': 'Выберите вариант ответа.'}, status=400)
    if not attempt_id:
        return JsonResponse({'error': 'Идентификатор попытки отсутствует.'}, status=400)

    session_attempt_id = request.session.get(f'attempt_{test_id}')
    if session_attempt_id and int(session_attempt_id) != int(attempt_id):
        return JsonResponse({'error': 'Несоответствие сессии. Обновите страницу.'}, status=403)

    with transaction.atomic():
        try:
            attempt = (
                TestAttempt.objects
                .select_for_update()
                .get(id=attempt_id, test=test, completed_at__isnull=True)
            )
        except TestAttempt.DoesNotExist:
            return JsonResponse({'error': 'Попытка не найдена или уже завершена.'}, status=400)

        if attempt.device_fingerprint and fingerprint and attempt.device_fingerprint != fingerprint:
            logger.warning(
                'Fingerprint mismatch for attempt %d: stored=%s received=%s',
                attempt.id, attempt.device_fingerprint, fingerprint
            )
            return JsonResponse({'error': 'Ошибка идентификации устройства.'}, status=403)

        question = attempt.get_current_question()
        if not question:
            return JsonResponse({'error': 'Все вопросы уже отвечены.'}, status=400)

        try:
            option = question.options.get(id=option_id)
        except AnswerOption.DoesNotExist:
            return JsonResponse({'error': 'Недопустимый вариант ответа.'}, status=400)

        UserAnswer.objects.get_or_create(
            attempt=attempt,
            question=question,
            defaults={'selected_option': option},
        )

        attempt.advance()

        total = test.questions.count()
        next_question = attempt.get_current_question()
        finished = next_question is None

        if finished:
            attempt.calculate_final_result()

    if finished:
        request.session.pop(f'attempt_{test_id}', None)

        return JsonResponse({
            'finished': True,
            'progress': 100,
            'result': {
                'title': attempt.final_result.title if attempt.final_result else None,
                'description': (
                    attempt.final_result.description if attempt.final_result else None
                ),
                'score': attempt.score,
                'total': total,
                'attempt_id': attempt.id,
            },
        })

    return JsonResponse({
        'finished': False,
        'question': _question_payload(next_question),
        'progress': round((attempt.current_question_index / total) * 100),
        'current': attempt.current_question_index,
        'total': total,
    })


@api_view(['GET'])
def api_result(request, id):
    try:
        attempt = TestAttempt.objects.select_related(
            'test', 'final_result', 'user'
        ).get(id=id)
    except TestAttempt.DoesNotExist:
        return Response({'error': 'Результат не найден'}, status=404)

    answers = (
        attempt.answers
        .select_related('question', 'selected_option', 'selected_option__result')
        .order_by('question__order', 'question__id')
    )

    total = attempt.test.questions.count()

    return Response({
        'attempt': {
            'id':           attempt.id,
            'score':        attempt.score,
            'completed_at': attempt.completed_at.strftime('%d.%m.%Y, %H:%M') if attempt.completed_at else None,
            'started_at':   attempt.started_at.strftime('%d.%m.%Y, %H:%M'),
        },
        'test': {
            'id':        attempt.test.id,
            'title':     attempt.test.title,
            'test_type': attempt.test.test_type,
            'is_one_time': attempt.test.is_one_time,
            'total': total,
        },
        'final_result': {
            'id':          attempt.final_result.id,
            'title':       attempt.final_result.title,
            'description': attempt.final_result.description,
        } if attempt.final_result else None,
        'answers': [
            {
                'question': {
                    'id':   a.question.id,
                    'text': a.question.text,
                },
                'selected_option': {
                    'id':         a.selected_option.id,
                    'text':       a.selected_option.text,
                    'is_correct': a.selected_option.is_correct,
                },
            }
            for a in answers
        ],
    })

from a_polls.models import Poll, PollQuestion, PollResponse, PollAnswer, PollAnswerOption, get_poll_stats
from a_polls.views import api_start as poll_api_start, api_answer as poll_api_answer

@api_view(['GET'])
@permission_classes([AllowAny])
def polls_list_view(request):
    limit = int(request.query_params.get('limit', 20))
    polls = (
        Poll.objects
        .filter(private=False)
        .prefetch_related('questions')
        .order_by('-created_at')[:limit]
    )
    return Response([
        {
            'id':               p.id,
            'title':            p.title,
            'description':      p.description,
            'is_active':        p.is_active,
            'results_public':   p.results_public,
            'questions_count':  p.questions.count(),
            'total_responses':  p.total_responses(),
        }
        for p in polls
    ])


@api_view(['GET'])
@permission_classes([AllowAny])
def poll_detail_view(request, poll_id):
    try:
        poll = Poll.objects.prefetch_related('questions__options').get(
            id=poll_id, private=False
        )
    except Poll.DoesNotExist:
        return Response({'error': 'Опрос не найден'}, status=404)

    if not poll.is_active:
        return Response({'error': 'Опрос закрыт'}, status=403)

    def serialize_question(q):
        data = {
            'id':       q.id,
            'text':     q.text,
            'type':     q.question_type,
            'required': q.required,
            'order':    q.order,
        }
        if q.question_type in (PollQuestion.TYPE_SINGLE, PollQuestion.TYPE_MULTIPLE):
            data['options'] = [{'id': o.id, 'text': o.text} for o in q.options.all()]
            data['max_selections'] = q.max_selections
        elif q.question_type == PollQuestion.TYPE_SCALE:
            data['scale_min']       = q.scale_min
            data['scale_max']       = q.scale_max
            data['scale_min_label'] = q.scale_min_label
            data['scale_max_label'] = q.scale_max_label
        return data

    return Response({
        'id':              poll.id,
        'title':           poll.title,
        'description':     poll.description,
        'is_active':       poll.is_active,
        'is_one_time':     poll.is_one_time,
        'results_public':  poll.results_public,
        'total_responses': poll.total_responses(),
        'questions':       [serialize_question(q) for q in poll.questions.all()],
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def poll_results_view(request, poll_id):
    try:
        poll = Poll.objects.get(id=poll_id)
    except Poll.DoesNotExist:
        return Response({'error': 'Опрос не найден'}, status=404)

    is_owner = request.user.is_authenticated and poll.owner == request.user
    if not poll.results_public and not is_owner and not request.user.is_staff:
        return Response({'error': 'Результаты скрыты автором'}, status=403)

    stats = get_poll_stats(poll)

    def serialize_question_stat(qs):
        q = qs['question']
        base = {
            'id':            q.id,
            'text':          q.text,
            'type':          q.question_type,
            'required':      q.required,
            'total_answers': qs['total_answers'],
        }
        if q.question_type in (PollQuestion.TYPE_SINGLE, PollQuestion.TYPE_MULTIPLE):
            base['options']   = [
                {'id': od['option'].id, 'text': od['option'].text,
                 'count': od['count'], 'pct': od['pct']}
                for od in qs['options']
            ]
            base['max_count'] = qs.get('max_count', 0)
        elif q.question_type == PollQuestion.TYPE_TEXT:
            base['text_answers'] = qs['text_answers']
        elif q.question_type in (PollQuestion.TYPE_RATING, PollQuestion.TYPE_SCALE):
            base['avg']          = qs['avg']
            # Ключи словаря в JSON всегда строки — конвертируем явно
            base['distribution'] = {str(k): v for k, v in qs['distribution'].items()}
            if q.question_type == PollQuestion.TYPE_SCALE:
                base['scale_min']       = q.scale_min
                base['scale_max']       = q.scale_max
                base['scale_min_label'] = q.scale_min_label
                base['scale_max_label'] = q.scale_max_label
        return base

    return Response({
        'poll': {
            'id':            poll.id,
            'title':         poll.title,
            'description':   poll.description,
            'is_active':     poll.is_active,
            'is_one_time':   poll.is_one_time,
            'questions_count': poll.questions.count(),
        },
        'is_owner':        is_owner,
        'total_complete':  stats['total_complete'],
        'total_started':   stats['total_started'],
        'completion_rate': stats['completion_rate'],
        'questions':       [serialize_question_stat(qs) for qs in stats['questions']],
    })


@api_view(['POST'])
def poll_toggle_view(request, poll_id):
    try:
        poll = Poll.objects.get(id=poll_id, owner=request.user)
    except Poll.DoesNotExist:
        return Response({'error': 'Опрос не найден'}, status=404)
    poll.is_active = not poll.is_active
    poll.save(update_fields=['is_active'])
    return Response({'is_active': poll.is_active})


@api_view(['DELETE'])
def poll_delete_view(request, poll_id):
    try:
        poll = Poll.objects.get(id=poll_id, owner=request.user)
    except Poll.DoesNotExist:
        return Response({'error': 'Опрос не найден'}, status=404)
    poll.delete()
    return Response({'success': True})

from a_polls.models import Poll, PollQuestion, PollOption

@api_view(['POST'])
def create_poll_api_view(request):
    data = request.data

    title          = str(data.get('title', '')).strip()
    description    = str(data.get('description', '')).strip()
    is_one_time    = bool(data.get('is_one_time', False))
    private        = bool(data.get('private', False))
    results_public = bool(data.get('results_public', True))
    questions_data = data.get('questions', [])

    if not title:
        return Response({'error': 'Укажите название опроса.'}, status=400)
    if len(title) > 255:
        return Response({'error': 'Название слишком длинное.'}, status=400)
    if not questions_data:
        return Response({'error': 'Добавьте хотя бы один вопрос.'}, status=400)
    if len(questions_data) > 100:
        return Response({'error': 'Слишком много вопросов (макс. 100).'}, status=400)

    from django.db import transaction
    with transaction.atomic():
        poll = Poll.objects.create(
            owner=request.user,
            title=title,
            description=description,
            is_one_time=is_one_time,
            private=private,
            results_public=results_public,
        )

        for q_idx, q_data in enumerate(questions_data):
            q_text = str(q_data.get('text', '')).strip()
            if not q_text:
                continue
            q_type = q_data.get('type', PollQuestion.TYPE_SINGLE)
            if q_type not in dict(PollQuestion.TYPE_CHOICES):
                q_type = PollQuestion.TYPE_SINGLE

            question = PollQuestion.objects.create(
                poll=poll,
                text=q_text,
                question_type=q_type,
                required=bool(q_data.get('required', True)),
                order=q_idx,
                max_selections=q_data.get('max_selections') or None,
                scale_min=int(q_data.get('scale_min', 1)),
                scale_max=max(int(q_data.get('scale_max', 10)), 2),
                scale_min_label=str(q_data.get('scale_min_label', ''))[:80],
                scale_max_label=str(q_data.get('scale_max_label', ''))[:80],
            )

            if q_type in (PollQuestion.TYPE_SINGLE, PollQuestion.TYPE_MULTIPLE):
                for opt_idx, opt in enumerate(q_data.get('options', [])[:20]):
                    opt_text = str(opt.get('text', '')).strip()
                    if opt_text:
                        PollOption.objects.create(
                            question=question,
                            text=opt_text[:500],
                            order=opt_idx,
                        )

    return Response({'success': True, 'poll_id': poll.id}, status=201)

from a_tests.models import Test, Question, AnswerOption, TestResult

@api_view(['POST'])
def create_test_api_view(request):
    data        = request.data
    title       = str(data.get('title', '')).strip()
    description = str(data.get('description', '')).strip()
    test_type   = data.get('test_type', 'quiz')
    is_one_time = bool(data.get('is_one_time', False))
    private     = bool(data.get('private', False))
    results_data  = data.get('results', [])
    questions_data = data.get('questions', [])

    if not title:
        return Response({'error': 'Укажите название теста.'}, status=400)
    if test_type not in ('quiz', 'personality'):
        return Response({'error': 'Недопустимый тип теста.'}, status=400)
    if not questions_data:
        return Response({'error': 'Добавьте хотя бы один вопрос.'}, status=400)
    if test_type == 'personality' and len(results_data) < 2:
        return Response({'error': 'Для теста на тип личности нужно минимум 2 варианта результата.'}, status=400)

    from django.db import transaction
    with transaction.atomic():
        test = Test.objects.create(
            owner=request.user,
            title=title,
            description=description,
            test_type=test_type,
            is_one_time=is_one_time,
            private=private,
        )

        # Создаём результаты (для personality)
        result_objects = []
        for r_data in results_data:
            r_title = str(r_data.get('title', '')).strip()
            if r_title:
                result_objects.append(TestResult.objects.create(
                    test=test,
                    title=r_title,
                    description=str(r_data.get('description', '')).strip(),
                ))

        # Создаём вопросы и варианты
        for q_idx, q_data in enumerate(questions_data):
            q_text = str(q_data.get('text', '')).strip()
            if not q_text:
                continue

            question = Question.objects.create(
                test=test,
                text=q_text,
                order=q_idx,
            )

            for opt_data in q_data.get('options', []):
                opt_text = str(opt_data.get('text', '')).strip()
                if not opt_text:
                    continue

                result_ref = None
                if test_type == 'personality':
                    r_idx = opt_data.get('result_index')
                    if r_idx is not None and 0 <= int(r_idx) < len(result_objects):
                        result_ref = result_objects[int(r_idx)]

                AnswerOption.objects.create(
                    question=question,
                    text=opt_text,
                    is_correct=bool(opt_data.get('is_correct', False)),
                    result=result_ref,
                )

    return Response({'success': True, 'test_id': test.id}, status=201)