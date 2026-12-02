from django.test import TestCase
from django.urls import reverse
from .models import User


class PasswordPolicyTests(TestCase):
    def setUp(self):
        self.valid_password = 'ValidPass@123'
        self.user = User.objects.create_user(
            username='policy_user',
            email='policy@example.com',
            password=self.valid_password,
            role='learner',
        )

    def _register(self, password):
        return self.client.post(
            reverse('register'),
            data={
                'username': 'new_learner',
                'email': 'new@example.com',
                'password1': password,
                'password2': password,
            },
        )

    def test_register_rejects_too_short_password(self):
        res = self._register('Ab1@xyz')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'at least 8 characters')
        self.assertFalse(User.objects.filter(username='new_learner').exists())

    def test_register_rejects_too_long_password(self):
        res = self._register('Abcdefgh1@1234567')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'must not exceed 16 characters')
        self.assertFalse(User.objects.filter(username='new_learner').exists())

    def test_register_rejects_missing_uppercase(self):
        res = self._register('lowercase@123')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'at least one uppercase letter')
        self.assertFalse(User.objects.filter(username='new_learner').exists())

    def test_register_rejects_missing_number(self):
        res = self._register('NoNumber@Pass')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'at least one number')
        self.assertFalse(User.objects.filter(username='new_learner').exists())

    def test_register_rejects_missing_special_character(self):
        res = self._register('NoSpecial123')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'at least one special character')
        self.assertFalse(User.objects.filter(username='new_learner').exists())

    def test_register_accepts_valid_password(self):
        res = self._register('StrongPass@99')
        self.assertRedirects(res, reverse('login'))
        self.assertTrue(User.objects.filter(username='new_learner').exists())

    def test_login_rejects_password_failing_complexity_rules(self):
        res = self.client.post(
            reverse('login'),
            data={'username': 'policy_user', 'password': 'weakpassword'},
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'at least one uppercase letter')
        self.assertContains(res, 'at least one number')
        self.assertContains(res, 'at least one special character')

    def test_login_rejects_too_long_password(self):
        res = self.client.post(
            reverse('login'),
            data={'username': 'policy_user', 'password': 'TooLong@Pass12345'},
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'must not exceed 16 characters')

    def test_login_succeeds_with_valid_password(self):
        res = self.client.post(
            reverse('login'),
            data={'username': 'policy_user', 'password': self.valid_password},
        )
        self.assertRedirects(res, reverse('home'))
