from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import exceptions
from django.contrib.auth import get_user_model
from mail_service.imap_service import IMAPService
from .models import Mailbox

User = get_user_model()

class MailcowTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        # We expect 'username' and 'password' from the frontend (which is the email address)
        email = attrs.get('username')
        password = attrs.get('password')

        if not email or not password:
            raise exceptions.AuthenticationFailed('Email and password required.')

        # 1. Attempt IMAP authentication to verify credentials against Mailcow
        try:
            service = IMAPService(email, password)
            with service.connect() as client:
                pass # Successfully logged in
        except Exception as e:
            raise exceptions.AuthenticationFailed(f"Invalid email or password. Underlying error: {str(e)}")

        # 2. Authentication successful via Mailcow! Auto-provision or fetch user
        user, user_created = User.objects.get_or_create(
            username=email, 
            defaults={'email': email}
        )

        if user_created:
            user.set_unusable_password() # Password is managed by Mailcow
            user.save()

        # 3. Auto-provision or update Mailbox record
        # Note: MVP assumes dummy encryption for demonstration.
        mailbox, mb_created = Mailbox.objects.update_or_create(
            email_address=email,
            user=user,
            defaults={
                'encrypted_password': password.encode('utf-8')  # MVP ONLY!
            }
        )

        # 4. Generate SimpleJWT tokens for this user
        refresh = self.get_token(user)

        data = {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }

        return data
