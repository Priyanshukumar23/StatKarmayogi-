from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from assessment.models import Assessment, Question, AssessmentAttempt, AttemptAnswer
from learning.models import Subject, Topic, CourseEnrollment
from .services import build_study_plan_prompt


class StudyPlanCourseFilterTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_sp',
            password='password123',
            role='admin',
        )
        self.learner = User.objects.create_user(
            username='learner_sp',
            password='password123',
            role='learner',
        )

        self.stats_subject = Subject.objects.create(name='Statistics Fundamentals 1')
        self.stats_topic = Topic.objects.create(
            subject=self.stats_subject,
            name='Descriptive Statistics',
        )
        self.stats_assessment = Assessment.objects.create(
            user=self.admin,
            subject=self.stats_subject,
            topic=self.stats_topic,
            title='Stats Quiz',
            total_questions=1,
        )
        self.stats_q = Question.objects.create(
            assessment=self.stats_assessment,
            question_text='Mean?',
            option_a='A',
            option_b='B',
            option_c='C',
            option_d='D',
            correct_answer='A',
            is_approved=True,
        )

        self.devops_subject = Subject.objects.create(name='Devops')
        self.devops_topic = Topic.objects.create(
            subject=self.devops_subject,
            name='Terraform',
        )
        self.devops_assessment = Assessment.objects.create(
            user=self.admin,
            subject=self.devops_subject,
            topic=self.devops_topic,
            title='Terraform Quiz',
            total_questions=1,
        )
        self.devops_q = Question.objects.create(
            assessment=self.devops_assessment,
            question_text='What is HCL?',
            option_a='A',
            option_b='B',
            option_c='C',
            option_d='D',
            correct_answer='A',
            is_approved=True,
        )

        # Learner took an old Statistics attempt, but is ONLY enrolled in Devops now
        stats_attempt = AssessmentAttempt.objects.create(
            user=self.learner,
            assessment=self.stats_assessment,
            submitted_at=timezone.now(),
            total_questions=1,
            correct_answers=0,
            score=0,
        )
        AttemptAnswer.objects.create(
            attempt=stats_attempt,
            question=self.stats_q,
            selected_answer='B',
            is_correct=False,
        )

        CourseEnrollment.objects.create(
            user=self.learner,
            subject=self.devops_subject,
            is_learning_done=True,
        )
        devops_attempt = AssessmentAttempt.objects.create(
            user=self.learner,
            assessment=self.devops_assessment,
            submitted_at=timezone.now(),
            total_questions=1,
            correct_answers=0,
            score=0,
        )
        AttemptAnswer.objects.create(
            attempt=devops_attempt,
            question=self.devops_q,
            selected_answer='B',
            is_correct=False,
        )

    def test_prompt_does_not_force_statistical_officers_domain(self):
        prompt = build_study_plan_prompt(
            [
                {
                    'topic': 'Terraform',
                    'subject': 'Devops',
                    'accuracy': 40.0,
                    'status': 'High Gap',
                }
            ],
            course_names=['Devops'],
        )
        self.assertNotIn('statistical officers', prompt.lower())
        self.assertIn('Target course(s): Devops', prompt)
        self.assertIn('Terraform', prompt)

    @patch('recommendations.views.generate_study_plan')
    def test_generate_plan_excludes_unenrolled_statistics_course(self, mock_gen):
        mock_gen.return_value = {
            'title': 'Devops 7-Day Plan',
            'summary': 'Focused on Terraform.',
            'days': [
                {
                    'day': i,
                    'title': f'Terraform Day {i}',
                    'objective': 'Master HCL',
                    'activities': ['Read Terraform docs'],
                }
                for i in range(1, 8)
            ],
        }

        self.client.force_login(self.learner)
        response = self.client.post(
            reverse('generate_plan'),
            data={'subject_id': str(self.devops_subject.id)},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Devops 7-Day Plan')

        passed_topics, = mock_gen.call_args[0]
        self.assertEqual(len(passed_topics), 1)
        self.assertEqual(passed_topics[0]['subject'], 'Devops')
        self.assertEqual(passed_topics[0]['topic'], 'Terraform')
        self.assertEqual(mock_gen.call_args[1]['course_names'], ['Devops'])
