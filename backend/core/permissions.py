from django.contrib.auth import get_user_model
from rest_framework.permissions import BasePermission, SAFE_METHODS

User = get_user_model()


class IsAuthenticatedAndRole(BasePermission):
    allowed_roles: set[str] = set()

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in self.allowed_roles)


class IsAdminUserRole(IsAuthenticatedAndRole):
    allowed_roles = {User.Role.ADMIN}


class IsBankerUserRole(IsAuthenticatedAndRole):
    allowed_roles = {User.Role.BANKER}


class IsAdminOrBankerUserRole(IsAuthenticatedAndRole):
    allowed_roles = {User.Role.ADMIN, User.Role.BANKER}


class ReadOnlyOrSelfClient(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if hasattr(obj, 'client'):
            return obj.client == request.user
        return False


class IsClientUserRole(IsAuthenticatedAndRole):
    allowed_roles = {User.Role.CLIENT}


