from rest_framework.permissions import BasePermission
from .models import Role
def role_for(user):
    if getattr(user, "is_staff", False): return "admin"
    return getattr(getattr(user, "profile", None), "role", None)
class IsReviewer(BasePermission):
    def has_permission(self, request, view): return role_for(request.user) in {Role.REVIEWER, "admin"}

