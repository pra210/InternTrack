import os

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User


class Command(BaseCommand):
    help = 'Resets the password for the existing production recruiter account.'

    def handle(self, *args, **options):
        password = os.environ.get('DJANGO_RECRUITER_NEW_PASSWORD')
        if not password:
            raise CommandError(
                'Set DJANGO_RECRUITER_NEW_PASSWORD to a new password.'
            )

        with transaction.atomic():
            recruiter = (
                User.objects.select_for_update()
                .filter(username='codecraft_hr')
                .first()
            )

            if recruiter is None:
                raise CommandError(
                    'The target recruiter account does not exist. '
                    'No account was modified.'
                )
            if recruiter.role != User.Role.COMPANY:
                raise CommandError(
                    'The target account is not a COMPANY account. '
                    'No account was modified.'
                )

            try:
                validate_password(password, user=recruiter)
            except ValidationError as error:
                raise CommandError(
                    'The new password failed Django password validation. '
                    'No account was modified.'
                ) from error

            recruiter.set_password(password)
            recruiter.save(update_fields=['password'])

        self.stdout.write('Recruiter password reset successfully.')
