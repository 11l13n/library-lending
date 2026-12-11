from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.translation import gettext_lazy as _

from loans.admin import LoanHistoryInline

from .models import User


class OwnedLoanInline(LoanHistoryInline):
    fk_name = "owner"


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = (*DjangoUserAdmin.fieldsets, (_("Профиль"), {
        "fields": ("display_name",),
    }))
    add_fieldsets = (*DjangoUserAdmin.add_fieldsets, (_("Профиль"), {
        "fields": ("display_name", "email"),
    }))
    list_display = (*DjangoUserAdmin.list_display, "display_name")
    search_fields = (*DjangoUserAdmin.search_fields, "display_name")
    inlines = (OwnedLoanInline,)
