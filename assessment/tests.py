from django.test import TestCase
from django.urls import reverse
from accounts.models import User
from learning.models import Subject, CourseEnrollment
from .models import Assessment, Question, AssessmentAttempt


class CourseEnrollmentAssessmentFlowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin1',
            password='password123',
            role='admin',
        )
        self.learner = User.objects.create_user(
            username='learner1',
            password='password123',
            role='learner',
        )
        self.course_a = Subject.objects.create(
            name='Probability Theory',
            description='Foundations of probability',
            documentation_link='https://docs.example.com/prob',
            video_link='https://youtube.com/watch?v=prob123',
        )
        self.course_b = Subject.objects.create(
            name='Sampling Methods',
            description='Survey sampling techniques',
        )

        self.assessment_a = Assessment.objects.create(
            user=self.admin,
            subject=self.course_a,
            title='Probability Quiz',
            total_questions=4,
        )
        self.questions_a = [
            Question.objects.create(
                assessment=self.assessment_a,
                question_text=f'Question {i}',
                option_a='A1',
                option_b='B1',
                option_c='C1',
                option_d='D1',
                correct_answer='A',
                is_approved=True,
            )
            for i in range(1, 5)
        ]

        self.assessment_b = Assessment.objects.create(
            user=self.admin,
            subject=self.course_b,
            title='Sampling Quiz',
            total_questions=1,
        )
        Question.objects.create(
            assessment=self.assessment_b,
            question_text='Sampling Q1',
            option_a='A1',
            option_b='B1',
            option_c='C1',
            option_d='D1',
            correct_answer='A',
            is_approved=True,
        )

    def test_full_enroll_self_paced_filter_and_75_percent_completion(self):
        self.client.force_login(self.learner)

        # 1. Before enrolling, no assessments are available
        res = self.client.get(reverse('learner_assessment_list'))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'Probability Quiz')
        self.assertNotContains(res, 'Sampling Quiz')

        # 2. Enroll in Course A and Course B
        self.client.post(reverse('enroll_course', args=[self.course_a.id]))
        self.client.post(reverse('enroll_course', args=[self.course_b.id]))

        home_res = self.client.get(reverse('home'))
        self.assertContains(home_res, 'My Enrolled Courses (2)')
        self.assertContains(home_res, 'Probability Theory')
        self.assertContains(home_res, 'Sampling Methods')

        # 3. Still blocked from starting assessment before marking self-paced done
        start_blocked = self.client.post(
            reverse('start_assessment', args=[self.assessment_a.id])
        )
        self.assertRedirects(start_blocked, reverse('learner_subject_list'))

        # 4. Open Course Detail before marking done -> shows links & Mark Completed button
        detail_res = self.client.get(reverse('course_detail', args=[self.course_a.id]))
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, 'https://docs.example.com/prob')
        self.assertContains(detail_res, 'https://youtube.com/watch?v=prob123')
        self.assertContains(detail_res, 'Mark This Course Completed (Self-Paced)')
        self.assertContains(detail_res, 'Withdraw / Drop Course')

        # Mark Course A done (self-paced) from course detail; Course B remains pending
        done_res = self.client.post(
            reverse('mark_course_done', args=[self.course_a.id]),
            data={'next': 'course_detail'},
            follow=True,
        )
        self.assertContains(done_res, 'Probability Quiz')

        avail_res = self.client.get(reverse('learner_assessment_list'))
        self.assertContains(avail_res, 'Probability Quiz')
        self.assertNotContains(avail_res, 'Sampling Quiz')

        # Filter explicitly by Course A
        filtered_res = self.client.get(
            f"{reverse('learner_assessment_list')}?subject={self.course_a.id}"
        )
        self.assertContains(filtered_res, 'Probability Quiz')

        # 5. Take assessment and score 50% (2/4) -> NOT completed, shows Try Again & incorrect count 2
        self.client.post(reverse('start_assessment', args=[self.assessment_a.id]))
        attempt_1 = AssessmentAttempt.objects.filter(user=self.learner).latest('id')
        fail_res = self.client.post(
            reverse('take_assessment', args=[attempt_1.id]),
            data={
                f'question_{self.questions_a[0].id}': 'A',
                f'question_{self.questions_a[1].id}': 'A',
                f'question_{self.questions_a[2].id}': 'B',
                f'question_{self.questions_a[3].id}': 'B',
            },
            follow=True,
        )
        self.assertEqual(fail_res.status_code, 200)
        self.assertContains(fail_res, 'Min 75% required')
        self.assertContains(fail_res, 'Try Again')
        self.assertContains(fail_res, reverse('start_assessment', args=[self.assessment_a.id]))

        enrollment_a = CourseEnrollment.objects.get(
            user=self.learner, subject=self.course_a
        )
        self.assertFalse(enrollment_a.is_completed)
        self.assertEqual(enrollment_a.best_score, 50.0)

        # 6. Click Try Again (re-attempt) and score 75% (3/4) -> Completed & shown in profile
        retry_res = self.client.post(
            reverse('start_assessment', args=[self.assessment_a.id]),
            follow=True,
        )
        self.assertEqual(retry_res.status_code, 200)
        attempt_2 = AssessmentAttempt.objects.filter(user=self.learner).latest('id')
        self.assertNotEqual(attempt_1.id, attempt_2.id)

        pass_res = self.client.post(
            reverse('take_assessment', args=[attempt_2.id]),
            data={
                f'question_{self.questions_a[0].id}': 'A',
                f'question_{self.questions_a[1].id}': 'A',
                f'question_{self.questions_a[2].id}': 'A',
                f'question_{self.questions_a[3].id}': 'B',
            },
            follow=True,
        )
        self.assertEqual(pass_res.status_code, 200)
        self.assertContains(pass_res, 'Course Completed!')

        enrollment_a.refresh_from_db()
        self.assertTrue(enrollment_a.is_completed)
        self.assertEqual(enrollment_a.best_score, 75.0)

        profile_res = self.client.get(reverse('profile'))
        self.assertEqual(profile_res.status_code, 200)
        self.assertContains(profile_res, 'Probability Theory')
        self.assertContains(profile_res, '75.0%')

        # 7. Withdraw / Drop Course B
        drop_res = self.client.post(
            reverse('drop_course', args=[self.course_b.id]),
            follow=True,
        )
        self.assertEqual(drop_res.status_code, 200)
        self.assertFalse(
            CourseEnrollment.objects.filter(
                user=self.learner, subject=self.course_b
            ).exists()
        )
