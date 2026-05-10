import json
import logging

from django.shortcuts import get_object_or_404, render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.db import transaction

from .models import (
    Test, TestAttempt, UserAnswer,
    AnswerOption, TestResult,
)

logger = logging.getLogger(__name__)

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


def tests_list(request):
    tests = (
        Test.objects
        .filter(private=False)
        .select_related('owner')
        .prefetch_related('questions')
    )
    return render(request, 'a_tests/list.html', {'tests': tests})


def test_page(request, test_id):
    test = get_object_or_404(Test, id=test_id, private=False)
    return render(request, 'a_tests/run.html', {'test': test})


def test_result_page(request, attempt_id):
    attempt = get_object_or_404(
        TestAttempt.objects.select_related('test', 'final_result', 'user'),
        id=attempt_id,
        completed_at__isnull=False,
    )
    answers = (
        attempt.answers
        .select_related('question', 'selected_option')
        .order_by('question__order', 'question__id')
    )
    total = attempt.test.questions.count()
    return render(request, 'a_tests/result.html', {
        'attempt': attempt,
        'answers': answers,
        'total': total,
    })



@login_required
def create_test(request):
    if request.method == 'GET':
        return render(request, 'a_tests/create.html')

    data, err = _parse_json(request)
    if err:
        return err

    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    test_type = data.get('test_type', Test.TYPE_QUIZ)
    is_one_time = bool(data.get('is_one_time', False))
    private = bool(data.get('private', False))
    questions_data = data.get('questions', [])
    results_data = data.get('results', [])

    if not title:
        return JsonResponse({'error': 'Укажите название теста.'}, status=400)
    if len(title) > 255:
        return JsonResponse({'error': 'Название слишком длинное (макс. 255 символов).'}, status=400)
    if test_type not in (Test.TYPE_QUIZ, Test.TYPE_PERSONALITY):
        return JsonResponse({'error': 'Неверный тип теста.'}, status=400)
    if not questions_data:
        return JsonResponse({'error': 'Добавьте хотя бы один вопрос.'}, status=400)
    if len(questions_data) > 100:
        return JsonResponse({'error': 'Слишком много вопросов (макс. 100).'}, status=400)

    with transaction.atomic():
        test = Test.objects.create(
            owner=request.user,
            title=title,
            description=description,
            test_type=test_type,
            is_one_time=is_one_time,
            private=private,
        )

        result_map = {}
        for idx, r in enumerate(results_data):
            r_title = str(r.get('title', '')).strip()
            if r_title:
                result_obj = TestResult.objects.create(
                    test=test,
                    title=r_title[:255],
                    description=str(r.get('description', '')).strip(),
                )
                result_map[str(idx)] = result_obj

        for q_order, q_data in enumerate(questions_data):
            q_text = str(q_data.get('text', '')).strip()
            if not q_text:
                continue
            question = test.questions.create(text=q_text, order=q_order)

            options = q_data.get('options', [])
            if not options:
                continue
            if len(options) > 20:
                options = options[:20] 

            for opt_order, opt in enumerate(options):
                opt_text = str(opt.get('text', '')).strip()
                if not opt_text:
                    continue
                result_ref = result_map.get(str(opt.get('result_index')))
                AnswerOption.objects.create(
                    question=question,
                    text=opt_text[:500],
                    is_correct=bool(opt.get('is_correct', False)),
                    result=result_ref,
                    order=opt_order,
                )

    logger.info('Test %d created by user %d', test.id, request.user.id)
    return JsonResponse({'success': True, 'test_id': test.id})


@login_required
@require_POST
def delete_test(request, test_id):
    test = get_object_or_404(Test, id=test_id, owner=request.user)
    test.delete()
    return redirect('tests_list')


