from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from .permissions import IsMailAdmin
from .models import Mailbox, User
from mail_service.mailcow_api import MailcowAdminAPI
from .serializers import MailcowTokenObtainPairSerializer


class MailcowTokenObtainPairView(TokenObtainPairView):
    serializer_class = MailcowTokenObtainPairSerializer


class LogoutView(APIView):
    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            return Response(status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response(status=status.HTTP_400_BAD_REQUEST)

class UserMeView(APIView):
    def get(self, request):
        try:
            mailbox = Mailbox.objects.filter(user=request.user).first()
            return Response({
                "id": request.user.id,
                "email": request.user.email,
                "role": request.user.role,
                "mailbox": mailbox.email_address if mailbox else None
            })
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AdminMailboxCreateView(APIView):
    permission_classes = [IsMailAdmin]

    def post(self, request):
        # MVP: Create local user and mailbox models.
        # In a full implementation, this calls Mailcow API here via mail_service
        email_address = request.data.get("email")
        password = request.data.get("password")  # Note: Encrypt in production!
        
        if not email_address or not password:
            return Response({"error": "Email and password required"}, status=status.HTTP_400_BAD_REQUEST)

        # 1. Create linked Django User if tracking
        user, created = User.objects.get_or_create(username=email_address, defaults={'email': email_address})
        if created:
            user.set_password(password)
            user.save()

        # Call Mailcow API directly
        try:
            local_part, domain = email_address.split('@')
            mailcow = MailcowAdminAPI()
            mailcow.create_mailbox(domain=domain, local_part=local_part, password=password, name=email_address)
        except Exception as e:
            return Response({"error": f"Mailcow Integration Failed: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # 2. Create Mailbox record
        # Note: MVP assumes dummy encryption for demonstration. 
        mailbox, mb_created = Mailbox.objects.get_or_create(
            email_address=email_address,
            defaults={
                'user': user,
                'encrypted_password': password.encode('utf-8')  # MVP ONLY!
            }
        )

        return Response({"message": "Mailbox created successfully", "mailbox_id": str(mailbox.id)}, status=status.HTTP_201_CREATED)
