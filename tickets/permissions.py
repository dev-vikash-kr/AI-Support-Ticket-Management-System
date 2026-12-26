from rest_framework.permissions import BasePermission


class IsCustomer(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == 'CUSTOMER'
        )




# : Restrict who can update and delete tickets

class TicketObjectPermission(BasePermission):

    def has_object_permission(self, request, view, obj):

        # Everyone who passes the queryset filtering can view.

        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True

        # ADMIN can update and delete.

        if request.user.role == 'ADMIN':
            return True

        # SUPPORT can update but cannot delete.

        if request.user.role == 'SUPPORT':
            return request.method in ['PUT', 'PATCH']

        # CUSTOMER cannot update or delete.

        return False



# Ticket Assignment
# Objective: ADMIN can assign customer tickets to SUPPORT employees.
# Create IsAdmin permission

class IsAdmin(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == 'ADMIN'
        )
    