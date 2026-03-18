from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import LogoutView, AdminMailboxCreateView, MailcowTokenObtainPairView, UserMeView

urlpatterns = [
    path('login', MailcowTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('login/refresh', TokenRefreshView.as_view(), name='token_refresh'),
    path('me', UserMeView.as_view(), name='auth_me'),
    path('logout', LogoutView.as_view(), name='auth_logout'),
    path('admin/mailbox/create', AdminMailboxCreateView.as_view(), name='admin_mailbox_create'),
]
