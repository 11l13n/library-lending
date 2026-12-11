from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.urls import reverse

from loans.models import Loan


def test_manager_group_and_individual_permission(
    client, member, other_member, other_loan, django_user_model,
):
    member.is_staff = True
    member.save(update_fields=["is_staff"])
    call_command("setup_loan_managers", member.username, verbosity=0)
    call_command("setup_loan_managers", member.username, verbosity=0)
    manager = django_user_model.objects.get(pk=member.pk)
    assert manager.groups.count() == 1
    assert manager.has_perm("loans.change_loan")
    assert manager.has_perm("loans.cancel_loan")
    assert not other_member.has_perm("loans.change_loan")

    reader_permission = Permission.objects.get(
        content_type__app_label="loans", codename="view_reader",
    )
    manager.user_permissions.add(reader_permission)
    assert django_user_model.objects.get(pk=manager.pk).has_perm(
        "loans.view_reader",
    )
    manager.user_permissions.remove(reader_permission)
    assert not django_user_model.objects.get(pk=manager.pk).has_perm(
        "loans.view_reader",
    )

    client.force_login(manager)
    detail_url = reverse("loans:detail", args=[other_loan.pk])
    assert client.get(detail_url).status_code == 404
    admin_list = reverse("admin:loans_loan_changelist")
    response = client.post(admin_list, {
        "action": "cancel_selected_loans", "_selected_action": other_loan.pk,
    })
    assert response.url == admin_list
    other_loan.refresh_from_db()
    assert other_loan.status == Loan.Status.CANCELLED
