
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.db import transaction
from django.utils import timezone
from pypdf import PdfReader

from .forms import AssessmentForm, QuestionForm, PDFQuestionGenerationForm
from .models import (
    Assessment,
    Question,
    AssessmentAttempt,
    AttemptAnswer
)
from .services import generate_mcqs
from django.db.models import Count, Q
from learning.models import CourseEnrollment

PASSING_PERCENTAGE = 75


def is_admin(user):
    return user.is_authenticated and user.role == 'admin'


def is_learner(user):
    return user.is_authenticated and user.role == 'learner'


def update_question_count(assessment):
    assessment.total_questions = assessment.questions.filter(
        is_approved=True
    ).count()
    assessment.save(update_fields=['total_questions'])


@login_required
@user_passes_test(is_admin)
def create_assessment(request):
    if request.method == 'POST':
        form = AssessmentForm(request.POST)
        if form.is_valid():
            assessment = form.save(commit=False)
            assessment.user = request.user
            assessment.save()
            return redirect('home')
    else:
        form = AssessmentForm()

    return render(request, 'assessment/assessment_form.html', {
        'form': form
    })


@login_required
@user_passes_test(is_admin)
def assessment_list(request):
    assessments = Assessment.objects.all().order_by('-created_at')

    return render(request, 'assessment/assessment_list.html', {
        'assessments': assessments
    })


@login_required
@user_passes_test(is_admin)
def add_question(request, assessment_id):
    assessment = get_object_or_404(Assessment, id=assessment_id)

    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.assessment = assessment
            question.source = 'manual'
            question.is_approved = True
            question.save()

            update_question_count(assessment)
            return redirect('assessment_list')
    else:
        form = QuestionForm()

    return render(request, 'assessment/question_form.html', {
        'form': form,
        'assessment': assessment
    })


@login_required
@user_passes_test(is_admin)
def question_list(request, assessment_id):
    assessment = get_object_or_404(Assessment, id=assessment_id)
    questions = assessment.questions.all()

    return render(request, 'assessment/question_list.html', {
        'assessment': assessment,
        'questions': questions
    })


@login_required
@user_passes_test(is_admin)
def edit_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)

    if request.method == 'POST':
        form = QuestionForm(request.POST, instance=question)

        if form.is_valid():
            form.save()
            update_question_count(question.assessment)
            return redirect(
                'question_list',
                assessment_id=question.assessment.id
            )
    else:
        form = QuestionForm(instance=question)

    return render(request, 'assessment/question_form.html', {
        'form': form,
        'assessment': question.assessment
    })


@login_required
@user_passes_test(is_admin)
def delete_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    assessment = question.assessment

    if request.method == 'POST':
        question.delete()
        update_question_count(assessment)

    return redirect('question_list', assessment_id=assessment.id)


@login_required
@user_passes_test(is_admin)
def generate_questions(request, assessment_id):
    assessment = get_object_or_404(Assessment, id=assessment_id)

    if request.method == 'POST':
        form = PDFQuestionGenerationForm(request.POST, request.FILES)

        if form.is_valid():
            try:
                pdf_file = form.cleaned_data['pdf_file']
                number = int(form.cleaned_data['number_of_questions'])

                reader = PdfReader(pdf_file)
                text = '\n'.join(
                    page.extract_text() or ''
                    for page in reader.pages
                )

                if not text.strip():
                    raise ValueError(
                        'No readable text found in this PDF. '
                        'Scanned PDFs are not supported.'
                    )

                text = text[:40000]
                generated_questions = generate_mcqs(text, number)

                with transaction.atomic():
                    for item in generated_questions:
                        Question.objects.create(
                            assessment=assessment,
                            question_text=item['question_text'],
                            option_a=item['option_a'],
                            option_b=item['option_b'],
                            option_c=item['option_c'],
                            option_d=item['option_d'],
                            correct_answer=item['correct_answer'],
                            source='ai',
                            is_approved=False
                        )

                update_question_count(assessment)

                messages.success(
                    request,
                    f'{len(generated_questions)} questions generated. '
                    'Review them before approval.'
                )

                return redirect(
                    'question_list',
                    assessment_id=assessment.id
                )

            except Exception as error:
                messages.error(request, str(error))

    else:
        form = PDFQuestionGenerationForm()

    return render(request, 'assessment/generate_questions.html', {
        'form': form,
        'assessment': assessment
    })


@login_required
@user_passes_test(is_admin)
@require_POST
def approve_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    question.is_approved = True
    question.save(update_fields=['is_approved'])

    update_question_count(question.assessment)
    messages.success(request, 'Question approved.')

    return redirect(
        'question_list',
        assessment_id=question.assessment.id
    )


@login_required
@user_passes_test(is_admin)
@require_POST
def reject_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    assessment = question.assessment

    if not question.is_approved:
        question.delete()
        messages.success(request, 'Question rejected and deleted.')

    update_question_count(assessment)

    return redirect(
        'question_list',
        assessment_id=assessment.id
    )


# LEARNER ASSESSMENT VIEWS


@login_required
@user_passes_test(is_learner)
def learner_assessment_list(request):
    eligible_enrollments = CourseEnrollment.objects.filter(
        user=request.user,
        is_learning_done=True
    ).select_related('subject').order_by('subject__name')

    pending_learning_enrollments = CourseEnrollment.objects.filter(
        user=request.user,
        is_learning_done=False
    ).select_related('subject').order_by('subject__name')

    eligible_subject_ids = [e.subject_id for e in eligible_enrollments]

    assessments = Assessment.objects.filter(
        questions__is_approved=True,
        subject_id__in=eligible_subject_ids
    ).select_related('subject', 'topic').distinct().order_by('-created_at')

    selected_subject_id = None
    subject_param = request.GET.get('subject')
    if subject_param and subject_param.isdigit():
        candidate_id = int(subject_param)
        if candidate_id in eligible_subject_ids:
            selected_subject_id = candidate_id
            assessments = assessments.filter(subject_id=selected_subject_id)

    submitted_attempts = AssessmentAttempt.objects.filter(
        user=request.user,
        submitted_at__isnull=False,
        assessment__in=assessments
    )
    best_scores = {}
    for attempt in submitted_attempts:
        pct = attempt.percentage
        prev = best_scores.get(attempt.assessment_id)
        if prev is None or pct > prev:
            best_scores[attempt.assessment_id] = pct

    assessment_items = [
        {
            'assessment': assessment,
            'best_score': best_scores.get(assessment.id),
            'passed': (best_scores.get(assessment.id) or 0) >= PASSING_PERCENTAGE,
        }
        for assessment in assessments
    ]

    return render(request, 'assessment/learner_assessment_list.html', {
        'assessments': assessments,
        'assessment_items': assessment_items,
        'eligible_enrollments': eligible_enrollments,
        'pending_learning_enrollments': pending_learning_enrollments,
        'selected_subject_id': selected_subject_id,
        'passing_percentage': PASSING_PERCENTAGE,
    })


@login_required
@user_passes_test(is_learner)
@require_POST
def start_assessment(request, assessment_id):
    assessment = get_object_or_404(Assessment, id=assessment_id)

    enrollment = CourseEnrollment.objects.filter(
        user=request.user,
        subject=assessment.subject
    ).first()

    if not enrollment:
        messages.error(
            request,
            f'Please enroll in "{assessment.subject.name}" and mark self-paced learning done first.'
        )
        return redirect('learner_subject_list')

    if not enrollment.is_learning_done:
        messages.error(
            request,
            f'Please mark "{assessment.subject.name}" as self-paced learning done before attempting its assessment.'
        )
        return redirect('learner_subject_list')

    question_count = assessment.questions.filter(
        is_approved=True
    ).count()

    if question_count == 0:
        messages.error(request, 'This assessment has no approved questions.')
        return redirect('learner_assessment_list')

    attempt = AssessmentAttempt.objects.create(
        user=request.user,
        assessment=assessment,
        total_questions=question_count
    )

    return redirect('take_assessment', attempt_id=attempt.id)


@login_required
@user_passes_test(is_learner)
def take_assessment(request, attempt_id):
    attempt = get_object_or_404(
        AssessmentAttempt,
        id=attempt_id,
        user=request.user
    )

    if attempt.submitted_at:
        return redirect('assessment_result', attempt_id=attempt.id)

    questions = attempt.assessment.questions.filter(
        is_approved=True
    ).order_by('id')

    if request.method == 'POST':
        if not questions.exists():
            messages.error(request, 'No approved questions are available.')
            return redirect('learner_assessment_list')

        correct_count = 0

        with transaction.atomic():
            for question in questions:
                selected_answer = request.POST.get(
                    f'question_{question.id}', ''
                ).upper()

                if selected_answer not in ['', 'A', 'B', 'C', 'D']:
                    selected_answer = ''

                is_correct = (
                    selected_answer == question.correct_answer
                    and selected_answer != ''
                )

                if is_correct:
                    correct_count += 1

                AttemptAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    selected_answer=selected_answer,
                    is_correct=is_correct
                )

            attempt.total_questions = questions.count()
            attempt.correct_answers = correct_count
            attempt.score = correct_count
            attempt.submitted_at = timezone.now()
            attempt.save(update_fields=[
                'total_questions',
                'correct_answers',
                'score',
                'submitted_at'
            ])

            enrollment = CourseEnrollment.objects.filter(
                user=request.user,
                subject=attempt.assessment.subject
            ).first()
            if enrollment:
                pct = attempt.percentage
                fields_to_update = []
                if pct > enrollment.best_score:
                    enrollment.best_score = pct
                    fields_to_update.append('best_score')
                if enrollment.is_learning_done and pct >= PASSING_PERCENTAGE and not enrollment.is_completed:
                    enrollment.is_completed = True
                    enrollment.completed_at = timezone.now()
                    fields_to_update.extend(['is_completed', 'completed_at'])
                if fields_to_update:
                    enrollment.save(update_fields=fields_to_update)

        return redirect('assessment_result', attempt_id=attempt.id)

    return render(request, 'assessment/take_assessment.html', {
        'attempt': attempt,
        'assessment': attempt.assessment,
        'questions': questions
    })


@login_required
@user_passes_test(is_learner)
def assessment_result(request, attempt_id):
    attempt = get_object_or_404(
        AssessmentAttempt,
        id=attempt_id,
        user=request.user
    )

    if not attempt.submitted_at:
        return redirect('take_assessment', attempt_id=attempt.id)

    answers = attempt.answers.select_related('question').all()
    enrollment = CourseEnrollment.objects.filter(
        user=request.user,
        subject=attempt.assessment.subject
    ).first()

    return render(request, 'assessment/assessment_result.html', {
        'attempt': attempt,
        'answers': answers,
        'incorrect_count': attempt.total_questions - attempt.correct_answers,
        'passed': attempt.percentage >= PASSING_PERCENTAGE,
        'passing_percentage': PASSING_PERCENTAGE,
        'enrollment': enrollment,
    })


@login_required
@user_passes_test(is_learner)
def my_attempts(request):
    attempts = AssessmentAttempt.objects.filter(
        user=request.user,
        submitted_at__isnull=False
    ).select_related('assessment').order_by('-submitted_at')

    return render(request, 'assessment/my_attempts.html', {
        'attempts': attempts
    })


@login_required
@user_passes_test(is_learner)
def competency_analysis(request):

    topic_stats = AttemptAnswer.objects.filter(
        attempt__user=request.user,
        attempt__submitted_at__isnull=False,
        question__assessment__topic__isnull=False
    ).values(
        'question__assessment__topic__id',
        'question__assessment__topic__name',
        'question__assessment__subject__name'
    ).annotate(
        total_answered=Count('id'),
        correct_answers=Count('id', filter=Q(is_correct=True))
    ).order_by(
        'question__assessment__subject__name',
        'question__assessment__topic__name'
    )

    topics = []

    total_answered = 0
    total_correct = 0

    for item in topic_stats:
        answered = item['total_answered']
        correct = item['correct_answers']

        percentage = round((correct / answered) * 100, 2)

        if percentage < 60:
            status = 'High Gap'
            status_color = 'red'
        elif percentage <= 80:
            status = 'Moderate Gap'
            status_color = 'amber'
        else:
            status = 'Proficient'
            status_color = 'green'

        topics.append({
            'name': item['question__assessment__topic__name'],
            'subject': item['question__assessment__subject__name'],
            'total_answered': answered,
            'correct_answers': correct,
            'percentage': percentage,
            'status': status,
            'status_color': status_color
        })

        total_answered += answered
        total_correct += correct

    overall_percentage = 0

    if total_answered:
        overall_percentage = round(
            (total_correct / total_answered) * 100, 2
        )

    context = {
        'topics': topics,
        'total_topics': len(topics),
        'total_answered': total_answered,
        'total_correct': total_correct,
        'overall_percentage': overall_percentage,
        'high_gap_count': sum(
            1 for topic in topics
            if topic['status'] == 'High Gap'
        ),
        'moderate_gap_count': sum(
            1 for topic in topics
            if topic['status'] == 'Moderate Gap'
        ),
        'proficient_count': sum(
            1 for topic in topics
            if topic['status'] == 'Proficient'
        )
    }

    return render(
        request,
        'assessment/competency_analysis.html',
        context
    )