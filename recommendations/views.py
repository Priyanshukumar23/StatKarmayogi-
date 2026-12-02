from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.db import transaction
from django.db.models import Count, Q

from assessment.models import AttemptAnswer
from learning.models import CourseEnrollment
from .models import StudyPlan, StudyPlanTask
from .services import generate_study_plan


def is_learner(user):
    return user.is_authenticated and user.role == 'learner'


def _build_topic_entry(topic_name, subject_name, total, correct):
    percentage = round((correct / total) * 100, 2)
    if percentage < 60:
        status = 'High Gap'
    elif percentage <= 80:
        status = 'Moderate Gap'
    else:
        status = 'Proficient'

    return {
        'topic': topic_name,
        'subject': subject_name,
        'accuracy': percentage,
        'status': status,
    }


@login_required
@user_passes_test(is_learner)
def study_plan(request):
    plan = StudyPlan.objects.filter(
        user=request.user,
        is_active=True
    ).prefetch_related('tasks').first()

    enrollments = CourseEnrollment.objects.filter(
        user=request.user
    ).select_related('subject').order_by('subject__name')

    return render(request, 'recommendations/study_plan.html', {
        'plan': plan,
        'enrollments': enrollments,
    })


@login_required
@user_passes_test(is_learner)
@require_POST
def generate_plan(request):
    enrollments = CourseEnrollment.objects.filter(
        user=request.user
    ).select_related('subject')
    enrolled_subject_ids = list(enrollments.values_list('subject_id', flat=True))

    if not enrolled_subject_ids:
        messages.error(
            request,
            'Enroll in a course and complete an assessment before generating a study plan.'
        )
        return redirect('study_plan')

    target_subject_ids = enrolled_subject_ids
    subject_id_param = request.POST.get('subject_id', '').strip()
    if subject_id_param.isdigit() and int(subject_id_param) in enrolled_subject_ids:
        target_subject_ids = [int(subject_id_param)]

    base_answers = AttemptAnswer.objects.filter(
        attempt__user=request.user,
        attempt__submitted_at__isnull=False,
        question__assessment__subject_id__in=target_subject_ids
    )

    topic_stats = base_answers.filter(
        question__assessment__topic__isnull=False
    ).values(
        'question__assessment__topic__name',
        'question__assessment__subject__name'
    ).annotate(
        total_answered=Count('id'),
        correct_answers=Count('id', filter=Q(is_correct=True))
    )

    topic_data = []
    for item in topic_stats:
        total = item['total_answered']
        if total == 0:
            continue
        topic_data.append(
            _build_topic_entry(
                item['question__assessment__topic__name'],
                item['question__assessment__subject__name'],
                total,
                item['correct_answers'],
            )
        )

    # Include assessments in the selected course(s) that have no Topic assigned
    untopiced_stats = base_answers.filter(
        question__assessment__topic__isnull=True
    ).values(
        'question__assessment__title',
        'question__assessment__subject__name'
    ).annotate(
        total_answered=Count('id'),
        correct_answers=Count('id', filter=Q(is_correct=True))
    )

    for item in untopiced_stats:
        total = item['total_answered']
        if total == 0:
            continue
        topic_data.append(
            _build_topic_entry(
                item['question__assessment__title'],
                item['question__assessment__subject__name'],
                total,
                item['correct_answers'],
            )
        )

    if not topic_data:
        messages.error(
            request,
            'Complete an assessment for your selected enrolled course before generating a study plan.'
        )
        return redirect('study_plan')

    course_names = sorted({entry['subject'] for entry in topic_data})

    try:
        data = generate_study_plan(topic_data, course_names=course_names)

        with transaction.atomic():
            StudyPlan.objects.filter(
                user=request.user,
                is_active=True
            ).update(is_active=False)

            plan = StudyPlan.objects.create(
                user=request.user,
                title=data['title'],
                summary=data['summary'],
                duration_days=7
            )

            StudyPlanTask.objects.bulk_create([
                StudyPlanTask(
                    plan=plan,
                    day_number=day['day'],
                    title=day['title'],
                    objective=day['objective'],
                    activities=day['activities']
                )
                for day in data['days']
            ])

        messages.success(request, 'Your personalized study plan has been generated.')

    except Exception as error:
        messages.error(request, f'Could not generate study plan: {error}')

    return redirect('study_plan')


@login_required
@user_passes_test(is_learner)
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(
        StudyPlanTask,
        id=task_id,
        plan__user=request.user,
        plan__is_active=True
    )

    task.is_completed = not task.is_completed
    task.save(update_fields=['is_completed'])

    messages.success(
        request,
        'Task status updated.'
    )

    return redirect('study_plan')
