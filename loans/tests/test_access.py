import pytest
from django.urls import resolve, reverse
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from loans.models import Loan


@pytest.mark.parametrize("route,args,view", [
    ("list", [], ListView), ("detail", [42], DetailView),
    ("create", [], CreateView), ("edit", [42], UpdateView),
])
def test_named_view_is_class_based(route, args, view):
    url = reverse(f"loans:{route}", args=args)
    assert issubclass(resolve(url).func.view_class, view)


@pytest.mark.parametrize("route,args,method", [
    ("list", [], "get"), ("overdue", [], "get"), ("detail", [42], "get"),
    ("create", [], "get"), ("create", [], "post"), ("edit", [42], "get"),
    ("edit", [42], "post"), ("cancel", [42], "post"),
])
def test_guest_is_redirected_to_login(client, route, args, method):
    url = reverse(f"loans:{route}", args=args)
    response = getattr(client, method)(url)
    assert response.status_code == 302
    assert response.url == f"{reverse('users:login')}?next={url}"


def test_loan_list_and_overdue_are_scoped(signed_in_client, loan, other_loan):
    response = signed_in_client.get(reverse("loans:list"), {"status": "all"})
    assert list(response.context["loans"]) == [loan]
    assert response.context["page_obj"].paginator.count == 1
    assert other_loan.book.title not in response.content.decode()
    response = signed_in_client.get(
        reverse("loans:overdue"), {"date": "9999-01-01"},
    )
    assert [row.pk for row in response.context["loans"]] == [loan.pk]


@pytest.mark.parametrize("route,method", [
    ("detail", "get"), ("edit", "get"), ("edit", "post"), ("cancel", "post"),
])
def test_foreign_loan_is_hidden_and_unchanged(
    signed_in_client, other_loan, loan_payload, route, method,
):
    url = reverse(f"loans:{route}", args=[other_loan.pk])
    response = getattr(signed_in_client, method)(url, loan_payload)
    assert response.status_code == 404
    original_book = other_loan.book_id
    other_loan.refresh_from_db()
    assert other_loan.book_id == original_book
    assert other_loan.status == Loan.Status.ACTIVE


def test_create_uses_owner_from_session(signed_in_client, member,
                                        other_member, loan_payload):
    response = signed_in_client.post(reverse("loans:create"), {
        **loan_payload, "owner": other_member.pk,
    })
    saved = Loan.objects.get(book_id=loan_payload["book"])
    assert response.url == reverse("loans:detail", args=[saved.pk])
    assert saved.owner_id == member.pk
    assert signed_in_client.get(response.url).context["loan"] == saved


def test_update_ignores_owner_in_form(signed_in_client, loan, other_member,
                                      loan_payload):
    url = reverse("loans:edit", args=[loan.pk])
    response = signed_in_client.post(url, {
        **loan_payload, "owner": other_member.pk,
    })
    assert response.status_code == 302
    old_owner = loan.owner_id
    loan.refresh_from_db()
    assert loan.owner_id == old_owner
