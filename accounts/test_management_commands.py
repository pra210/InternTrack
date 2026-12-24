import os
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from accounts.models import User


class ResetRecruiterPasswordTests(TestCase):
    target_username = 'codecraft_hr'
    old_password = 'OldRecruiterPassword123!'
    new_password = 'UniqueRecruiterPassword-2026!'

    def create_user(self, username, role=User.Role.COMPANY, password=None):
        return User.objects.create_user(
            username=username,
            email=f'{username}@example.com',
            password=password or self.old_password,
            role=role,
        )

    def test_resets_only_target_company_password(self):
        target = self.create_user(self.target_username)
        other = self.create_user('other_recruiter')
        target_original = {
            'email': target.email,
            'role': target.role,
            'is_staff': target.is_staff,
            'is_superuser': target.is_superuser,
            'is_active': target.is_active,
        }
        other_password = other.password
        output = StringIO()

        with patch.dict(
            os.environ,
            {'DJANGO_RECRUITER_NEW_PASSWORD': self.new_password},
            clear=True,
        ):
            call_command('reset_recruiter_password', stdout=output)

        target.refresh_from_db()
        other.refresh_from_db()
        self.assertTrue(target.check_password(self.new_password))
        self.assertFalse(target.check_password(self.old_password))
        self.assertEqual(
            {
                'email': target.email,
                'role': target.role,
                'is_staff': target.is_staff,
                'is_superuser': target.is_superuser,
                'is_active': target.is_active,
            },
            target_original,
        )
        self.assertEqual(other.password, other_password)
        self.assertTrue(other.check_password(self.old_password))
        self.assertNotIn(self.new_password, output.getvalue())

    def test_missing_environment_password_aborts_without_modifying_account(self):
        target = self.create_user(self.target_username)

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(CommandError):
                call_command('reset_recruiter_password')

        target.refresh_from_db()
        self.assertTrue(target.check_password(self.old_password))

    def test_missing_target_account_aborts_without_creating_one(self):
        with patch.dict(
            os.environ,
            {'DJANGO_RECRUITER_NEW_PASSWORD': self.new_password},
            clear=True,
        ):
            with self.assertRaises(CommandError):
                call_command('reset_recruiter_password')

        self.assertFalse(
            User.objects.filter(username=self.target_username).exists(),
        )

    def test_non_company_target_aborts_without_modifying_account(self):
        target = self.create_user(
            self.target_username,
            role=User.Role.STUDENT,
        )

        with patch.dict(
            os.environ,
            {'DJANGO_RECRUITER_NEW_PASSWORD': self.new_password},
            clear=True,
        ):
            with self.assertRaises(CommandError):
                call_command('reset_recruiter_password')

        target.refresh_from_db()
        self.assertEqual(target.role, User.Role.STUDENT)
        self.assertTrue(target.check_password(self.old_password))

    def test_weak_password_aborts_without_modifying_account(self):
        target = self.create_user(self.target_username)
        weak_password = 'password'

        with patch.dict(
            os.environ,
            {'DJANGO_RECRUITER_NEW_PASSWORD': weak_password},
            clear=True,
        ):
            with self.assertRaises(CommandError) as context:
                call_command('reset_recruiter_password')

        target.refresh_from_db()
        self.assertTrue(target.check_password(self.old_password))
        self.assertEqual(
            str(context.exception),
            'The new password failed Django password validation. '
            'No account was modified.',
        )
