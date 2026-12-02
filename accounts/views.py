from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from assessment.models import AssessmentAttempt
from learning.models import CourseEnrollment
from .forms import RegistrationForm


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            return redirect('login')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile(request):
    enrollments = CourseEnrollment.objects.filter(
        user=request.user
    ).select_related('subject').order_by('-enrolled_at')

    completed_courses = [e for e in enrollments if e.is_completed]
    in_progress_courses = [e for e in enrollments if not e.is_completed]
    attempts_count = AssessmentAttempt.objects.filter(
        user=request.user,
        submitted_at__isnull=False
    ).count()

    return render(request, 'accounts/profile.html', {
        'enrollments': enrollments,
        'completed_courses': completed_courses,
        'in_progress_courses': in_progress_courses,
        'enrolled_count': enrollments.count(),
        'learning_done_count': sum(1 for e in enrollments if e.is_learning_done),
        'completed_count': len(completed_courses),
        'attempts_count': attempts_count,
    })
