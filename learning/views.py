from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from django.utils import timezone
from django.views.decorators.http import require_POST
from pypdf import PdfReader
from docx import Document
from .forms import LearningMaterialForm
from .models import LearningMaterial
from .models import Subject, Topic, CourseEnrollment
from .forms import SubjectForm, TopicForm
from assessment.models import Assessment, AssessmentAttempt


def extract_text_from_file(file_field):
    extension = file_field.name.split('.')[-1].lower()

    with file_field.open('rb') as file:
        if extension == 'pdf':
            reader = PdfReader(file)
            return '\n'.join(
                page.extract_text() or '' for page in reader.pages
            )

        elif extension == 'docx':
            document = Document(file)
            return '\n'.join(
                paragraph.text for paragraph in document.paragraphs
            )

        elif extension == 'txt':
            return file.read().decode('utf-8', errors='replace')

    return ''


def extract_text(material):
    return extract_text_from_file(material.file)


@login_required
def upload_material(request):
    if request.method == 'POST':
        form = LearningMaterialForm(request.POST, request.FILES)

        if form.is_valid():
            material = form.save(commit=False)
            material.user = request.user
            material.save()

            material.extracted_text = extract_text(material)
            material.save(update_fields=['extracted_text'])

            return redirect('home')
    else:
        form = LearningMaterialForm()

    return render(request, 'learning/upload.html', {'form': form})


@login_required
def material_list(request):
    materials = LearningMaterial.objects.filter(user=request.user).order_by('-uploaded_at')

    return render(request, 'learning/material_list.html', {
        'materials': materials
    })


@login_required
def delete_material(request, material_id):
    material = get_object_or_404(
        LearningMaterial,
        id=material_id,
        user=request.user
    )

    if request.method == 'POST':
        material.file.delete(save=False)
        material.delete()

    return redirect('material_list')


@login_required
@user_passes_test(lambda user: user.is_authenticated and user.role == 'admin')
def create_subject(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            return redirect('subject_list')
    else:
        form = SubjectForm()

    return render(request, 'learning/subject_form.html', {
        'form': form
    })


@login_required
@user_passes_test(lambda user: user.is_authenticated and user.role == 'admin')
def edit_subject(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)

    if request.method == 'POST':
        form = SubjectForm(request.POST, request.FILES, instance=subject)

        if form.is_valid():
            form.save()
            return redirect('subject_list')
    else:
        form = SubjectForm(instance=subject)

    return render(request, 'learning/subject_form.html', {
        'form': form,
        'edit_mode': True,
        'subject': subject,
    })


@login_required
@user_passes_test(lambda user: user.is_authenticated and user.role == 'admin')
def create_topic(request):
    if request.method == 'POST':
        form = TopicForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('subject_list')
    else:
        form = TopicForm()

    return render(request, 'learning/topic_form.html', {
        'form': form
    })


@login_required
@user_passes_test(lambda user: user.is_authenticated and user.role == 'admin')
def subject_list(request):
    subjects = Subject.objects.prefetch_related('topics').all()

    return render(request, 'learning/subject_list.html', {
        'subjects': subjects
    })


@login_required
@user_passes_test(lambda user: user.is_authenticated and user.role == 'admin')
def delete_subject(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)

    if request.method == 'POST':
        if subject.syllabus:
            subject.syllabus.delete(save=False)
        subject.delete()

    return redirect('subject_list')


@login_required
@user_passes_test(lambda user: user.is_authenticated and user.role == 'admin')
def edit_topic(request, topic_id):
    topic = get_object_or_404(Topic, id=topic_id)

    if request.method == 'POST':
        form = TopicForm(request.POST, instance=topic)

        if form.is_valid():
            form.save()
            return redirect('subject_list')
    else:
        form = TopicForm(instance=topic)

    return render(request, 'learning/topic_form.html', {
        'form': form,
        'edit_mode': True
    })


@login_required
@user_passes_test(lambda user: user.is_authenticated and user.role == 'admin')
def delete_topic(request, topic_id):
    topic = get_object_or_404(Topic, id=topic_id)

    if request.method == 'POST':
        topic.delete()

    return redirect('subject_list')


@login_required
def learner_subject_list(request):
    query = request.GET.get('q', '').strip()
    subjects = Subject.objects.prefetch_related('topics').all()
    if query:
        subjects = subjects.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(topics__name__icontains=query)
        ).distinct()

    enrollments = CourseEnrollment.objects.filter(
        user=request.user
    ).select_related('subject').order_by('-enrolled_at')
    enrollment_map = {e.subject_id: e for e in enrollments}

    subject_items = [
        {
            'subject': subject,
            'enrollment': enrollment_map.get(subject.id),
        }
        for subject in subjects
    ]

    return render(request, 'learning/learner_subjects.html', {
        'subject_items': subject_items,
        'search_query': query,
        'enrollments': enrollments,
        'enrolled_count': enrollments.count(),
        'learning_done_count': sum(1 for e in enrollments if e.is_learning_done),
        'completed_count': sum(1 for e in enrollments if e.is_completed),
    })


@login_required
@require_POST
def enroll_course(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    enrollment, created = CourseEnrollment.objects.get_or_create(
        user=request.user,
        subject=subject
    )

    if created:
        messages.success(
            request,
            f'Enrolled in "{subject.name}". Complete your self-paced study and mark this course done.'
        )
    else:
        messages.info(request, f'You are already enrolled in "{subject.name}".')

    if request.POST.get('next') == 'home':
        return redirect('home')
    return redirect('learner_subject_list')


@login_required
@require_POST
def mark_course_done(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    enrollment = get_object_or_404(
        CourseEnrollment,
        user=request.user,
        subject=subject
    )

    if not enrollment.is_learning_done:
        enrollment.is_learning_done = True
        enrollment.learning_done_at = timezone.now()
        enrollment.save(update_fields=['is_learning_done', 'learning_done_at'])
        messages.success(
            request,
            f'Self-paced learning marked done for "{subject.name}". You can now take its assessments (75% required to complete).'
        )

    if request.POST.get('next') == 'home':
        return redirect('home')
    if request.POST.get('next') == 'profile':
        return redirect('profile')
    if request.POST.get('next') == 'course_detail':
        return redirect('course_detail', subject_id=subject.id)
    return redirect('learner_subject_list')


@login_required
@require_POST
def drop_course(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    enrollment = CourseEnrollment.objects.filter(
        user=request.user,
        subject=subject
    ).first()

    if enrollment:
        enrollment.delete()
        messages.info(request, f'You have withdrawn from "{subject.name}".')

    next_target = request.POST.get('next')
    if next_target == 'home':
        return redirect('home')
    if next_target == 'profile':
        return redirect('profile')
    return redirect('learner_subject_list')


@login_required
def course_detail(request, subject_id):
    subject = get_object_or_404(
        Subject.objects.prefetch_related('topics'),
        id=subject_id
    )
    enrollment = CourseEnrollment.objects.filter(
        user=request.user,
        subject=subject
    ).first()

    is_pdf = False
    file_extension = ''
    syllabus_text = ''
    if subject.syllabus:
        extension = subject.syllabus.name.split('.')[-1].lower()
        file_extension = extension.upper()
        is_pdf = extension == 'pdf'
        if not is_pdf:
            syllabus_text = extract_text_from_file(subject.syllabus)

    course_assessments = []
    if enrollment and enrollment.is_learning_done:
        assessments = Assessment.objects.filter(
            subject=subject,
            questions__is_approved=True
        ).distinct().order_by('-created_at')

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

        course_assessments = [
            {
                'assessment': assessment,
                'best_score': best_scores.get(assessment.id),
                'passed': (best_scores.get(assessment.id) or 0) >= 75,
            }
            for assessment in assessments
        ]

    return render(request, 'learning/course_detail.html', {
        'subject': subject,
        'enrollment': enrollment,
        'is_pdf': is_pdf,
        'file_extension': file_extension,
        'syllabus_text': syllabus_text,
        'course_assessments': course_assessments,
        'passing_percentage': 75,
    })


@login_required
def view_subject_syllabus(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)

    if not subject.syllabus:
        raise Http404('No syllabus uploaded for this subject.')

    extension = subject.syllabus.name.split('.')[-1].lower()
    is_pdf = extension == 'pdf'
    syllabus_text = ''

    if not is_pdf:
        syllabus_text = extract_text_from_file(subject.syllabus)

    return render(request, 'learning/subject_syllabus.html', {
        'subject': subject,
        'is_pdf': is_pdf,
        'syllabus_text': syllabus_text,
        'file_extension': extension.upper(),
    })
