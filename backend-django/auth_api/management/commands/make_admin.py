from django.core.management.base import BaseCommand
from auth_api.models import User

class Command(BaseCommand):
    help = 'Promotes an existing user to the ADMIN role'

    def add_arguments(self, parser):
        parser.add_argument('email', type=str, help='Email address of the user to promote')

    def handle(self, *args, **kwargs):
        email = kwargs['email']
        try:
            user = User.objects.get(username=email)
            if user.role == 'ADMIN':
                self.stdout.write(self.style.WARNING(f'User {email} is already an ADMIN.'))
            else:
                user.role = 'ADMIN'
                user.save()
                self.stdout.write(self.style.SUCCESS(f'Successfully promoted {email} to ADMIN.'))
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User {email} does not exist. They must login via the frontend first to be provisioned.'))
