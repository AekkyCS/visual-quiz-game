import csv
import io
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Count
from django.http import HttpResponse

from .models import Category, Question, Choice, GameSession


@login_required
def admin_dashboard(request):
    stats = {
        'total_questions': Question.objects.count(),
        'active_questions': Question.objects.filter(is_active=True).count(),
        'categories': Category.objects.count(),
        'sessions': GameSession.objects.filter(is_complete=True).count(),
    }
    recent_sessions = GameSession.objects.filter(is_complete=True).order_by('-completed_at')[:5]
    return render(request, 'quiz/admin/dashboard.html', {'stats': stats, 'recent_sessions': recent_sessions})


@login_required
def questions_list(request):
    qs = Question.objects.select_related('category').all()
    category_filter = request.GET.get('category')
    difficulty_filter = request.GET.get('difficulty')
    active_filter = request.GET.get('active')
    search = request.GET.get('q', '')

    if category_filter:
        qs = qs.filter(category__id=category_filter)
    if difficulty_filter:
        qs = qs.filter(difficulty=difficulty_filter)
    if active_filter == '1':
        qs = qs.filter(is_active=True)
    if search:
        qs = qs.filter(text__icontains=search)

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page', 1))
    categories = Category.objects.all()
    return render(request, 'quiz/admin/questions.html', {
        'page_obj': page_obj,
        'categories': categories,
        'category_filter': category_filter,
        'difficulty_filter': difficulty_filter,
        'active_filter': active_filter,
        'search': search,
    })


@login_required
def add_question(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        category_id = request.POST.get('category')
        difficulty = request.POST.get('difficulty', 'Medium')
        time_limit = int(request.POST.get('time_limit', 30))
        explanation = request.POST.get('explanation', '')
        correct = request.POST.get('correct', 'A').upper()

        errors = []
        if not text:
            errors.append('Question text is required.')
        if not category_id:
            errors.append('Category is required.')

        choices_data = {}
        for label in ['A', 'B', 'C', 'D']:
            val = request.POST.get(f'choice_{label}', '').strip()
            if not val:
                errors.append(f'Choice {label} is required.')
            choices_data[label] = val

        if not errors:
            with transaction.atomic():
                q = Question.objects.create(
                    text=text,
                    category_id=category_id,
                    difficulty=difficulty,
                    time_limit=time_limit,
                    explanation=explanation,
                )
                for label, text_val in choices_data.items():
                    Choice.objects.create(
                        question=q,
                        label=label,
                        text=text_val,
                        is_correct=(label == correct),
                    )
            messages.success(request, 'Question saved successfully!')
            return redirect('admin_questions')
        else:
            for e in errors:
                messages.error(request, e)

    return render(request, 'quiz/admin/add_question.html', {'categories': categories})


@login_required
def toggle_question(request, pk):
    q = get_object_or_404(Question, pk=pk)
    q.is_active = not q.is_active
    q.save(update_fields=['is_active'])
    return redirect(request.META.get('HTTP_REFERER', 'admin_questions'))


@login_required
def delete_question(request, pk):
    q = get_object_or_404(Question, pk=pk)
    if request.method == 'POST':
        q.delete()
        messages.success(request, 'Question deleted.')
    return redirect('admin_questions')


@login_required
def bulk_upload(request):
    if request.method == 'POST':
        uploaded_file = request.FILES.get('file')
        duplicate_mode = request.POST.get('duplicate_mode', 'skip')

        if not uploaded_file:
            messages.error(request, 'No file uploaded.')
            return redirect('admin_bulk_upload')

        filename = uploaded_file.name.lower()
        try:
            if filename.endswith('.csv'):
                rows = _parse_csv(uploaded_file)
            elif filename.endswith('.xlsx') or filename.endswith('.xls'):
                rows = _parse_excel(uploaded_file)
            else:
                messages.error(request, 'Only CSV and Excel files are supported.')
                return redirect('admin_bulk_upload')
        except Exception as e:
            messages.error(request, f'Error reading file: {e}')
            return redirect('admin_bulk_upload')

        if request.POST.get('confirmed') == '1':
            results = _import_rows(rows, duplicate_mode)
            messages.success(request, f'Imported {results["imported"]} questions. Skipped {results["skipped"]}.')
            return redirect('admin_questions')

        # Preview
        preview_rows, errors = _validate_rows(rows)
        request.session['bulk_rows'] = rows
        return render(request, 'quiz/admin/bulk_upload.html', {
            'preview_rows': preview_rows[:5],
            'errors': errors,
            'total': len(rows),
            'will_import': len(rows) - len(errors),
            'show_preview': True,
        })

    return render(request, 'quiz/admin/bulk_upload.html', {})


def _parse_csv(file_obj):
    content = file_obj.read().decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(content))
    return [dict(row) for row in reader]


def _parse_excel(file_obj):
    import openpyxl
    wb = openpyxl.load_workbook(file_obj)
    ws = wb.active
    headers = [str(c.value or '').strip().lower() for c in ws[1]]
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        rows.append({headers[i]: (str(v).strip() if v is not None else '') for i, v in enumerate(row)})
    return rows


def _validate_rows(rows):
    preview = []
    errors = []
    required = ['question', 'choice_a', 'choice_b', 'choice_c', 'choice_d', 'correct', 'category']
    categories = {c.name.lower(): c for c in Category.objects.all()}

    for i, row in enumerate(rows, 1):
        # Normalise keys
        row = {k.lower().replace(' ', '_'): v for k, v in row.items()}
        missing = [f for f in required if not row.get(f)]
        if missing:
            errors.append({'row': i, 'msg': f"Missing '{missing[0]}' field"})
            continue
        cat_name = row['category'].lower()
        if cat_name not in categories:
            errors.append({'row': i, 'msg': f"Category '{row['category']}' not found in DB"})
            continue
        correct = row['correct'].upper()
        if correct not in ['A', 'B', 'C', 'D']:
            errors.append({'row': i, 'msg': f"'correct' must be A/B/C/D, got '{correct}'"})
            continue
        if Question.objects.filter(text__iexact=row['question']).exists():
            errors.append({'row': i, 'msg': 'Duplicate question text'})
            continue
        preview.append({
            'question': row['question'][:60],
            'category': row['category'],
            'difficulty': row.get('difficulty', 'Medium'),
            'correct': correct,
        })
    return preview, errors


def _import_rows(rows, duplicate_mode='skip'):
    categories = {c.name.lower(): c for c in Category.objects.all()}
    imported = 0
    skipped = 0
    required = ['question', 'choice_a', 'choice_b', 'choice_c', 'choice_d', 'correct', 'category']

    with transaction.atomic():
        for row in rows:
            row = {k.lower().replace(' ', '_'): v for k, v in row.items()}
            if any(not row.get(f) for f in required):
                skipped += 1
                continue
            cat_name = row['category'].lower()
            if cat_name not in categories:
                skipped += 1
                continue
            correct = row['correct'].upper()
            if correct not in ['A', 'B', 'C', 'D']:
                skipped += 1
                continue

            existing = Question.objects.filter(text__iexact=row['question']).first()
            if existing:
                if duplicate_mode == 'skip':
                    skipped += 1
                    continue
                elif duplicate_mode == 'overwrite':
                    existing.delete()
                else:
                    skipped += 1
                    continue

            q = Question.objects.create(
                text=row['question'],
                category=categories[cat_name],
                difficulty=row.get('difficulty', 'Medium') or 'Medium',
                time_limit=int(row['time_limit']) if row.get('time_limit') and str(row['time_limit']).isdigit() else 30,
                explanation=row.get('explanation', '') or '',
            )
            for label in ['A', 'B', 'C', 'D']:
                Choice.objects.create(
                    question=q,
                    label=label,
                    text=row[f'choice_{label.lower()}'],
                    is_correct=(label == correct),
                )
            imported += 1

    return {'imported': imported, 'skipped': skipped}


@login_required
def download_template(request, fmt='csv'):
    headers = ['question', 'choice_a', 'choice_b', 'choice_c', 'choice_d', 'correct', 'category', 'difficulty', 'time_limit', 'explanation']
    sample = ['What is Django?', 'A Python web framework', 'A JavaScript library', 'A database engine', 'An operating system', 'A', 'Python', 'Easy', '30', 'Django is a high-level Python web framework.']

    if fmt == 'xlsx':
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(headers)
        ws.append(sample)
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="quiz_template.xlsx"'
        wb.save(response)
        return response

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="quiz_template.csv"'
    writer = csv.writer(response)
    writer.writerow(headers)
    writer.writerow(sample)
    return response


@login_required
def admin_categories(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        icon = request.POST.get('icon', '📚').strip()
        if name:
            Category.objects.get_or_create(name=name, defaults={'icon': icon})
            messages.success(request, f'Category "{name}" created.')
        return redirect('admin_categories')

    categories = Category.objects.annotate(q_count=Count('questions'))
    return render(request, 'quiz/admin/categories.html', {'categories': categories})


@login_required
def admin_sessions(request):
    sessions = GameSession.objects.filter(is_complete=True).select_related('category').order_by('-completed_at')
    paginator = Paginator(sessions, 20)
    page_obj = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'quiz/admin/sessions.html', {'page_obj': page_obj})
