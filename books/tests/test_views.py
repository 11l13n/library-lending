import pytest
from django.urls import reverse


@pytest.mark.parametrize("route", ["books:list", "loans:statistics"])
@pytest.mark.django_db
def test_catalog_and_statistics_are_public(client, route):
    assert client.get(reverse(route)).status_code == 200


def test_book_availability_remains_public_but_loan_history_is_private(
    client, signed_in_client, other_loan,
):
    url = other_loan.book.get_absolute_url()
    response = signed_in_client.get(url)
    assert response.status_code == 200
    assert response.context["book"].is_issued
    assert response.context["history"] == []
    assert response.context["active_loan"] is None
    assert other_loan.reader.name not in response.content.decode()
    client.logout()
    response = client.get(url)
    assert response.context["book"].is_issued
    assert response.context["history"] == []
