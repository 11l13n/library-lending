from django.contrib import admin

from .models import Loan, Reader


class LoanHistoryInline(admin.TabularInline):
    model = Loan
    fields = ("book", "reader", "issue_date", "return_date", "status")
    readonly_fields = fields
    extra = 0
    show_change_link = True
    can_delete = False

    def get_queryset(self, request):
        return super().get_queryset(request).with_people_and_books()

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Reader)
class ReaderAdmin(admin.ModelAdmin):
    list_display = ("name", "ticket")
    search_fields = ("name", "ticket")
    ordering = ("name", "id")
    inlines = (LoanHistoryInline,)


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = (
        "id", "book", "reader", "owner", "issue_date", "return_date", "status",
    )
    list_select_related = ("book", "reader", "owner")
    actions = ("cancel_selected_loans",)
    list_filter = ("status", "issue_date", "return_date")
    search_fields = (
        "book__title", "reader__name", "reader__ticket", "owner__username",
    )
    ordering = ("-issue_date", "-id")
    date_hierarchy = "issue_date"

    def get_readonly_fields(self, request, obj=None):
        if obj and not request.user.has_perm("loans.cancel_loan"):
            return ("status", "return_date")
        return super().get_readonly_fields(request, obj)

    def has_cancel_permission(self, request):
        return (self.has_change_permission(request)
                and request.user.has_perm("loans.cancel_loan"))

    @admin.action(
        permissions=["cancel"], description="Отменить активные выдачи",
    )
    def cancel_selected_loans(self, request, queryset):
        count = queryset.active().update(status=Loan.Status.CANCELLED)
        self.message_user(request, f"Отменено выдач: {count}.")
