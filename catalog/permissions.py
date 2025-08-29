from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsAdminDeleteOnly(BasePermission):
    """Allow deletes only for superusers; others pass through."""
    def has_permission(self, request, view):
        if request.method == "DELETE":
            return bool(request.user and request.user.is_superuser)
        return True

class IsStaffOrReadOnly(BasePermission):
    """Staff can create/update; everyone can read."""
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)

class IsOwnerOrReadOnly(BasePermission):
    """Object owner can modify; others read-only."""
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return getattr(obj, "user_id", None) == getattr(request.user, "id", None)
