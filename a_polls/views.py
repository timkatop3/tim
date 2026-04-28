import json
import logging

from django.shortcuts import get_object_or_404, render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.core.exceptions import PermissionDenied

from .models import (
    Poll, PollQuestion, PollOption,
    PollResponse, PollAnswer, PollAnswerOption,
    get_poll_stats,
)

logger = logging.getLogger(__name__)


def _get_ip(request) -> str:
    fwd = request.META.get('HTTP_X_FORWARDED_FOR')
    if fwd:
        return fwd.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '')


def _parse_json(request):
    try:
        return json.loads(request.body), None
    except (json.JSONDecodeError, ValueError):
        return None, JsonResponse({'error': 'Некорректный JSON.'}, status=400)


def _question_payload(q: PollQuestion) -> dict:
    payload = {
        'id': q.id,
        'text': q.text,
        'type': q.question_type,
        'required': q.required,
    }
    if q.question_type in (PollQuestion.TYPE_SINGLE, PollQuestion.TYPE_MULTIPLE):
        payload['options'] = list(q.options.values('id', 'text'))
        payload['max_selections'] = q.max_selections
    elif q.question_type == PollQuestion.TYPE_SCALE:
        payload['scale_min'] = q.scale_min
        payload['scale_max'] = q.scale_max
        payload['scale_min_label'] = q.scale_min_label
        payload['scale_max_label'] = q.scale_max_label
    return payload



def polls_list(request):
    polls = (
        Poll.objects
        .filter(private=False)
        .select_related('owner')
        .prefetch_related('questions')
    )
    return render(request, 'a_polls/list.html', {'polls': polls})


def poll_page(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, private=False)
    return render(request, 'a_polls/run.html', {'poll': poll})


def poll_results_page(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id)

    is_owner = request.user.is_authenticated and poll.owner == request.user
    if not poll.results_public and not is_owner and not request.user.is_staff:
        raise PermissionDenied

    stats = get_poll_stats(poll)
    return render(request, 'a_polls/results.html', {
        'poll': poll,
        'stats': stats,
        'is_owner': is_owner,
    })

 

@login_required
def create_poll(request):
    if request.method == 'GET':
        return render(request, 'a_polls/create.html')

    data, err = _parse_json(request)
    if err:
        return err

    title         = str(data.get('title', '')).strip()
    description   = str(data.get('description', '')).strip()
    is_one_time   = bool(data.get('is_one_time', False))
    private       = bool(data.get('private', False))
    results_public = bool(data.get('results_public', True))
    questions_data = data.get('questions', [])

    if not title:
        return JsonResponse({'error': 'Укажите название опроса.'}, status=400)
    if len(title) > 255:
        return JsonResponse({'error': 'Название слишком длинное.'}, status=400)
    if not questions_data:
        return JsonResponse({'error': 'Добавьте хотя бы один вопрос.'}, status=400)
    if len(questions_data) > 100:
        return JsonResponse({'error': 'Слишком много вопросов (макс. 100).'}, status=400)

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

    logger.info('Poll %d created by user %d', poll.id, request.user.id)
    return JsonResponse({'success': True, 'poll_id': poll.id})


@login_required
@require_POST
def delete_poll(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, owner=request.user)
    poll.delete()
    return redirect('polls_list')


@login_required
@require_POST
def toggle_poll_active(request, poll_id):
    """Открывает/закрывает приём ответов."""
    poll = get_object_or_404(Poll, id=poll_id, owner=request.user)
    poll.is_active = not poll.is_active
    poll.save(update_fields=['is_active'])
    return JsonResponse({'is_active': poll.is_active})



@never_cache
@require_POST
def api_start(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, private=False)

    if not poll.is_active:
        return JsonResponse({'error': 'Опрос закрыт и не принимает новых ответов.'}, status=403)

    data, err = _parse_json(request)
    if err:
        return err

    fingerprint = str(data.get('fingerprint', '')).strip()[:128]

    if poll.is_blocked_for_fingerprint(fingerprint):
        return JsonResponse(
            {'error': 'Этот опрос можно пройти только один раз с вашего устройства.'},
            status=403,
        )

    total = poll.questions.count()
    if total == 0:
        return JsonResponse({'error': 'В опросе пока нет вопросов.'}, status=400)

    with transaction.atomic():
        response_obj = None
        if fingerprint:
            response_obj = (
                PollResponse.objects
                .select_for_update()
                .filter(poll=poll, device_fingerprint=fingerprint, completed_at__isnull=True)
                .first()
            )
        if not response_obj:
            response_obj = PollResponse.objects.create(
                poll=poll,
                user=request.user if request.user.is_authenticated else None,
                ip_address=_get_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                device_fingerprint=fingerprint,
            )

    request.session[f'poll_response_{poll_id}'] = response_obj.id

    question = response_obj.get_current_question()
    return JsonResponse({
        'response_id': response_obj.id,
        'question': _question_payload(question),
        'progress': round((response_obj.current_question_index / total) * 100),
        'current': response_obj.current_question_index + 1,
        'total': total,
    })



@never_cache
@require_POST
def api_answer(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, private=False)

    data, err = _parse_json(request)
    if err:
        return err

    fingerprint  = str(data.get('fingerprint', '')).strip()[:128]
    response_id  = data.get('response_id')
    question_id  = data.get('question_id')
    skip         = bool(data.get('skip', False))

    option_ids    = data.get('option_ids')
    text_value    = str(data.get('text_value', '')).strip()[:5000]
    numeric_value = data.get('numeric_value')

    if not response_id or not question_id:
        return JsonResponse({'error': 'Отсутствуют обязательные поля.'}, status=400)

    session_rid = request.session.get(f'poll_response_{poll_id}')
    if session_rid and int(session_rid) != int(response_id):
        return JsonResponse({'error': 'Несоответствие сессии. Обновите страницу.'}, status=403)

    with transaction.atomic():
        try:
            response_obj = (
                PollResponse.objects
                .select_for_update()
                .get(id=response_id, poll=poll, completed_at__isnull=True)
            )
        except PollResponse.DoesNotExist:
            return JsonResponse({'error': 'Сессия не найдена или уже завершена.'}, status=400)

        if (response_obj.device_fingerprint and fingerprint
                and response_obj.device_fingerprint != fingerprint):
            logger.warning('Poll fingerprint mismatch: response=%d', response_obj.id)
            return JsonResponse({'error': 'Ошибка идентификации устройства.'}, status=403)

        question = response_obj.get_current_question()
        if question is None:
            return JsonResponse({'error': 'Все вопросы уже отвечены.'}, status=400)
        if question.id != int(question_id):
            return JsonResponse({'error': 'Неверный вопрос. Обновите страницу.'}, status=400)

        if question.required and skip:
            return JsonResponse({'error': 'Этот вопрос обязателен.'}, status=400)

        if not skip:
            qtype = question.question_type

            if qtype == PollQuestion.TYPE_SINGLE:
                if not option_ids or len(option_ids) != 1:
                    return JsonResponse({'error': 'Выберите один вариант.'}, status=400)
                if not question.options.filter(id=option_ids[0]).exists():
                    return JsonResponse({'error': 'Недопустимый вариант.'}, status=400)

            elif qtype == PollQuestion.TYPE_MULTIPLE:
                if not option_ids:
                    return JsonResponse({'error': 'Выберите хотя бы один вариант.'}, status=400)
                max_sel = question.max_selections
                if max_sel and len(option_ids) > max_sel:
                    return JsonResponse(
                        {'error': f'Можно выбрать не более {max_sel} вариантов.'}, status=400,
                    )
                valid_ids = set(question.options.values_list('id', flat=True))
                if not all(oid in valid_ids for oid in option_ids):
                    return JsonResponse({'error': 'Один из вариантов недопустим.'}, status=400)

            elif qtype == PollQuestion.TYPE_TEXT:
                if not text_value:
                    return JsonResponse({'error': 'Введите ответ.'}, status=400)

            elif qtype == PollQuestion.TYPE_RATING:
                try:
                    nv = float(numeric_value)
                    if nv not in (1, 2, 3, 4, 5):
                        raise ValueError
                except (TypeError, ValueError):
                    return JsonResponse({'error': 'Оценка должна быть от 1 до 5.'}, status=400)
                numeric_value = nv

            elif qtype == PollQuestion.TYPE_SCALE:
                try:
                    nv = int(numeric_value)
                    if not (question.scale_min <= nv <= question.scale_max):
                        raise ValueError
                except (TypeError, ValueError):
                    return JsonResponse(
                        {'error': f'Значение должно быть от {question.scale_min} до {question.scale_max}.'},
                        status=400,
                    )
                numeric_value = float(nv)

        answer, created = PollAnswer.objects.get_or_create(
            response=response_obj,
            question=question,
            defaults={
                'text_value': text_value if not skip else '',
                'numeric_value': numeric_value if not skip else None,
                'skipped': skip,
            },
        )

        if created and not skip and option_ids:
            for oid in option_ids:
                try:
                    opt = PollOption.objects.get(id=oid, question=question)
                    PollAnswerOption.objects.get_or_create(answer=answer, option=opt)
                except PollOption.DoesNotExist:
                    pass

        response_obj.advance()

        total = poll.questions.count()
        next_question = response_obj.get_current_question()
        finished = next_question is None

        if finished:
            response_obj.mark_complete()

    if finished:
        request.session.pop(f'poll_response_{poll_id}', None)
        return JsonResponse({
            'finished': True,
            'progress': 100,
            'results_url': f'/polls/polls/{poll_id}/results/' if poll.results_public else None,
        })

    return JsonResponse({
        'finished': False,
        'question': _question_payload(next_question),
        'progress': round((response_obj.current_question_index / total) * 100),
        'current': response_obj.current_question_index,
        'total': total,
    })
