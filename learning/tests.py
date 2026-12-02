import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from accounts.models import User
from .models import Subject


class SubjectResourcesTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_user',
            password='password123',
            role='admin',
        )
        self.learner = User.objects.create_user(
            username='learner_user',
            password='password123',
            role='learner',
        )

    def test_create_subject_renders_three_tabs(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('create_subject'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Upload Syllabus')
        self.assertContains(response, 'Documentation Link')
        self.assertContains(response, 'Video Link')

    def test_create_subject_with_resources_and_learner_views_syllabus(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                self.client.force_login(self.admin)
                syllabus_file = SimpleUploadedFile(
                    'stats_syllabus.txt',
                    b'Unit 1: Probability Distributions\nUnit 2: Hypothesis Testing',
                    content_type='text/plain',
                )

                response = self.client.post(
                    reverse('create_subject'),
                    data={
                        'name': 'Applied Statistics',
                        'description': 'Core statistical inference.',
                        'syllabus': syllabus_file,
                        'documentation_link': 'https://docs.example.com/stats',
                        'video_link': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
                    },
                )
                self.assertRedirects(response, reverse('subject_list'))

                subject = Subject.objects.get(name='Applied Statistics')
                self.assertTrue(bool(subject.syllabus))
                self.assertEqual(subject.documentation_link, 'https://docs.example.com/stats')
                self.assertEqual(subject.video_link, 'https://www.youtube.com/watch?v=dQw4w9WgXcQ')

                self.client.force_login(self.learner)
                explore_response = self.client.get(reverse('learner_subject_list'))
                self.assertEqual(explore_response.status_code, 200)
                self.assertContains(explore_response, 'View Syllabus')
                self.assertContains(explore_response, 'https://docs.example.com/stats')
                self.assertContains(explore_response, 'https://www.youtube.com/watch?v=dQw4w9WgXcQ')

                syllabus_response = self.client.get(
                    reverse('view_subject_syllabus', args=[subject.id])
                )
                self.assertEqual(syllabus_response.status_code, 200)
                self.assertContains(syllabus_response, 'Unit 1: Probability Distributions')

    def test_search_courses_filters_by_name(self):
        Subject.objects.create(name='Devops', description='Intro to devops tools')
        Subject.objects.create(name='Statistics Fundamentals 1', description='Probability')

        self.client.force_login(self.learner)
        res = self.client.get(f"{reverse('learner_subject_list')}?q=devops")
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Devops')
        self.assertNotContains(res, 'Statistics Fundamentals 1')
