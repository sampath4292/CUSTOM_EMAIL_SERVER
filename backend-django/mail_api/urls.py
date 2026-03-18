from django.urls import path
from .views import FolderListView, InboxView, MessageDetailView, AttachmentDownloadView, SendMailView

urlpatterns = [
    path('folders', FolderListView.as_view(), name='mail_folders'),
    path('inbox', InboxView.as_view(), name='mail_inbox'),
    path('message/<int:msg_id>', MessageDetailView.as_view(), name='mail_message_detail'),
    path('attachment/<int:msg_id>/<int:attachment_id>', AttachmentDownloadView.as_view(), name='mail_attachment'),
    path('send', SendMailView.as_view(), name='mail_send'),
]
