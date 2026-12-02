from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_material, name='upload_material'),
    path('materials/', views.material_list, name='material_list'),
    path('materials/delete/<int:material_id>/', views.delete_material, name='delete_material'),

    path('subjects/create/', views.create_subject, name='create_subject'),
    path('topics/create/', views.create_topic, name='create_topic'),
    path('subjects/', views.subject_list, name='subject_list'),
    path(
        'subjects/edit/<int:subject_id>/',
        views.edit_subject,
        name='edit_subject'
    ),
    path(
        'subjects/delete/<int:subject_id>/',
        views.delete_subject,
        name='delete_subject'
    ),
    path(
        'subjects/<int:subject_id>/syllabus/',
        views.view_subject_syllabus,
        name='view_subject_syllabus'
    ),
    path(
        'topics/edit/<int:topic_id>/',
        views.edit_topic,
        name='edit_topic'
    ),
    path(
        'topics/delete/<int:topic_id>/',
        views.delete_topic,
        name='delete_topic'
    ),
    path('explore/', views.learner_subject_list, name='learner_subject_list'),
    path('subjects/<int:subject_id>/', views.course_detail, name='course_detail'),
    path('subjects/<int:subject_id>/enroll/', views.enroll_course, name='enroll_course'),
    path('subjects/<int:subject_id>/drop/', views.drop_course, name='drop_course'),
    path('subjects/<int:subject_id>/mark-done/', views.mark_course_done, name='mark_course_done'),
]
