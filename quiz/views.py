import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Count
from django.core.paginator import Paginator
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from .models import Category, Question, GameSession, SessionAnswer, Choice


def home_view(request):
    categories = Category.objects.annotate(q_count=Count('questions')).filter(q_count__gt=0)
    return render(request, 'quiz/home.html', {'categories': categories})


@require_POST
def start_game_view(request):
    player_name = request.POST.get('player_name', '').strip()
    category_id = request.POST.get('category_id') or None
    num_questions = int(request.POST.get('num_questions', 10))

    if not player_name:
        return redirect('home')

    category = None
    qs = Question.objects.filter(is_active=True)
    if category_id:
        category = get_object_or_404(Category, id=category_id)
        qs = qs.filter(category=category)

    qs = qs.order_by('?')[:num_questions]
    question_ids = list(qs.values_list('id', flat=True))

    if not question_ids:
        return redirect('home')

    session = GameSession.objects.create(
        player_name=player_name,
        category=category,
        total_questions=len(question_ids),
    )

    request.session[f'game_{session.id}_questions'] = question_ids
    request.session[f'game_{session.id}_index'] = 0

    return redirect('game', session_id=session.id)


def game_view(request, session_id):
    session = get_object_or_404(GameSession, id=session_id)
    if session.is_complete:
        return redirect('result', session_id=session_id)
    return render(request, 'quiz/game.html', {'session': session})


def next_question_api(request, session_id):
    session = get_object_or_404(GameSession, id=session_id)
    if session.is_complete:
        return JsonResponse({'complete': True})

    question_ids = request.session.get(f'game_{session_id}_questions', [])
    index = request.session.get(f'game_{session_id}_index', 0)

    if index >= len(question_ids):
        return JsonResponse({'complete': True})

    q = get_object_or_404(Question, id=question_ids[index])
    choices_data = [{'label': c.label, 'text': c.text} for c in q.choices.all()]

    return JsonResponse({
        'complete': False,
        'question_number': index + 1,
        'total_questions': session.total_questions,
        'question_id': q.id,
        'question_text': q.text,
        'category': q.category.name,
        'difficulty': q.difficulty,
        'time_limit': q.time_limit,
        'choices': choices_data,
    })


@require_POST
def submit_answer_view(request, session_id):
    session = get_object_or_404(GameSession, id=session_id)
    if session.is_complete:
        return JsonResponse({'error': 'Session complete'}, status=400)

    data = json.loads(request.body)
    question_id = data.get('question_id')
    choice_label = data.get('choice_label', '').upper()
    time_taken_ms = data.get('time_taken_ms', 0)

    q = get_object_or_404(Question, id=question_id)
    correct = q.correct_choice()
    chosen = q.choices.filter(label=choice_label).first() if choice_label else None
    is_correct = chosen and chosen.is_correct

    SessionAnswer.objects.create(
        session=session,
        question=q,
        chosen_choice=chosen,
        is_correct=is_correct,
        time_taken_ms=time_taken_ms,
    )

    if is_correct:
        from django.conf import settings
        session.score += getattr(settings, 'SCORE_PER_CORRECT', 10)
        session.save(update_fields=['score'])

    # Advance index
    idx_key = f'game_{session_id}_index'
    q_key = f'game_{session_id}_questions'
    index = request.session.get(idx_key, 0) + 1
    request.session[idx_key] = index
    request.session.modified = True

    total = len(request.session.get(q_key, []))
    questions_remaining = total - index

    if questions_remaining <= 0:
        session.is_complete = True
        session.completed_at = timezone.now()
        session.save(update_fields=['is_complete', 'completed_at'])
        _broadcast_score(session)

    return JsonResponse({
        'is_correct': bool(is_correct),
        'correct_label': correct.label if correct else '',
        'correct_text': correct.text if correct else '',
        'explanation': q.explanation,
        'current_score': session.score,
        'questions_remaining': questions_remaining,
    })


def _broadcast_score(session):
    try:
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)('leaderboard', {
            'type': 'score.update',
            'player': session.player_name,
            'score': session.score,
            'category': session.category.name if session.category else 'All',
        })
    except Exception:
        pass


def result_view(request, session_id):
    session = get_object_or_404(GameSession, id=session_id, is_complete=True)
    answers = session.answers.select_related('question', 'chosen_choice').all()
    return render(request, 'quiz/result.html', {
        'session': session,
        'answers': answers,
    })


def leaderboard_view(request):
    sessions = GameSession.objects.filter(is_complete=True).select_related('category')
    paginator = Paginator(sessions, 10)
    page = request.GET.get('page', 1)
    page_obj = paginator.get_page(page)
    return render(request, 'quiz/leaderboard.html', {'page_obj': page_obj})
