from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.http import HttpResponse
from mail_service.imap_service import IMAPService
from mail_service.smtp_service import SMTPService
from auth_api.models import Mailbox
import base64


def get_mailbox_credentials(user):
    # MVP: fetches the first mailbox and decodes dummy unencrypted bytes.
    # In production, securely decrypt this payload!
    mailbox = Mailbox.objects.filter(user=user).first()
    if not mailbox:
        raise Exception("No mailbox configured for this user.")
    return mailbox.email_address, mailbox.encrypted_password.decode('utf-8')


class FolderListView(APIView):
    def get(self, request):
        try:
            email, pwd = get_mailbox_credentials(request.user)
            service = IMAPService(email, pwd)
            # MVP: just return hardcoded subset or let IMAP return all
            folders = service.fetch_folders()
            return Response(folders)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class InboxView(APIView):
    def get(self, request):
        try:
            page = int(request.GET.get('page', 1))
            limit = int(request.GET.get('limit', 50))
            folder = request.GET.get('folder', 'INBOX')
            email, pwd = get_mailbox_credentials(request.user)
            
            service = IMAPService(email, pwd)
            messages = service.fetch_inbox(folder=folder, page=page, limit=limit)
            return Response({"messages": messages, "page": page, "limit": limit, "folder": folder})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MessageDetailView(APIView):
    def get(self, request, msg_id):
        try:
            folder = request.GET.get('folder', 'INBOX')
            email, pwd = get_mailbox_credentials(request.user)
            service = IMAPService(email, pwd)
            detail = service.fetch_message_detail(folder=folder, msg_id=int(msg_id))
            return Response(detail)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, msg_id):
        try:
            folder = request.GET.get('folder', 'INBOX')
            email, pwd = get_mailbox_credentials(request.user)
            service = IMAPService(email, pwd)
            service.delete_message(folder=folder, msg_id=int(msg_id))
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AttachmentDownloadView(APIView):
    def get(self, request, msg_id, attachment_id):
        try:
            folder = request.GET.get('folder', 'INBOX')
            email, pwd = get_mailbox_credentials(request.user)
            service = IMAPService(email, pwd)
            attachment = service.fetch_attachment(folder=folder, msg_id=int(msg_id), attachment_id=int(attachment_id))
            
            if not attachment:
                return Response({"error": "Attachment not found"}, status=status.HTTP_404_NOT_FOUND)
                
            decoded_file = base64.b64decode(attachment['payload'])
            response = HttpResponse(decoded_file, content_type=attachment['content_type'])
            response['Content-Disposition'] = f'attachment; filename="{attachment["filename"]}"'
            return response
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SendMailView(APIView):
    def post(self, request):
        try:
            to_addresses = request.data.get('to', [])
            subject = request.data.get('subject', '')
            html_content = request.data.get('body', '')
            
            if not to_addresses or not subject or not html_content:
                return Response({"error": "Missing 'to', 'subject', or 'body'"}, status=status.HTTP_400_BAD_REQUEST)

            email, pwd = get_mailbox_credentials(request.user)
            service = SMTPService(email, pwd)
            service.send_email(to_addresses=to_addresses, subject=subject, html_content=html_content)
            
            return Response({"message": "Email sent successfully."}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
