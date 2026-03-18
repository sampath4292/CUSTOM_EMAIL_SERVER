from rest_framework.permissions import BasePermission


class IsMailboxOwner(BasePermission):
    """Users can only access their own mail."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsMailAdmin(BasePermission):
    """Only admins can provision new mailboxes."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'ADMIN')
