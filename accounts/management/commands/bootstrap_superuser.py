import os

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction

from accounts.models import User


class Command(BaseCommand):
    help = 'Creates the first production superuser when none exists.'

    def handle(self, *args, **options):
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write('Superuser already exists; bootstrap skipped.')
            return

        username = os.environ.get('DJANGO_SUPERUSER_USERNAME', '').strip()
        email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '').strip()
        password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')

        if not username or not email or not password:
            raise CommandError(
                'Bootstrap credentials are incomplete. Set '
                'DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL, and '
                'DJANGO_SUPERUSER_PASSWORD.'
            )

        try:
            validate_email(email)
            validate_password(
                password,
                user=User(username=username, email=email),
            )
        except ValidationError as error:
            raise CommandError(
                'Bootstrap credentials failed validation. '
                'No account was created.'
            ) from error

        if User.objects.filter(username=username).exists():
            raise CommandError(
                'The requested username belongs to an existing account. '
                'Bootstrap aborted without modifying it.'
            )
        if User.objects.filter(email__iexact=email).exists():
            raise CommandError(
                'The requested email belongs to an existing account. '
                'Bootstrap aborted without modifying it.'
            )

        try:
            with transaction.atomic():
                User.objects.create_superuser(
                    username=username,
                    email=email,
                    password=password,
                    role=User.Role.ADMIN,
                )
        except IntegrityError as error:
            raise CommandError(
                'A conflicting account identifier exists. '
                'Bootstrap aborted without modifying existing accounts.'
            ) from error

        self.stdout.write('Production superuser created successfully.')
