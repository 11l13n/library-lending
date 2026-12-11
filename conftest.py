import pytest
from django.utils import timezone

from books.models import Book
from loans.models import Loan, Reader


@pytest.fixture
def password():
    return "Library-Test-8!regress"


@pytest.fixture
def member(db, django_user_model, password):
    return django_user_model.objects.create_user(
        username="librarian", email="librarian@example.test",
        password=password,
    )


@pytest.fixture
def other_member(db, django_user_model):
    return django_user_model.objects.create_user(username="other_librarian")


@pytest.fixture
def book(db):
    return Book.objects.create(title="Вишнёвый сад", author="А. П. Чехов")


@pytest.fixture
def reader(db):
    return Reader.objects.create(name="Учебный читатель", ticket="ТЕСТ-1")


@pytest.fixture
def loan(member, book, reader):
    return Loan.objects.create(
        owner=member, book=book, reader=reader,
        issue_date=timezone.localdate(),
    )


@pytest.fixture
def other_loan(other_member, reader):
    book = Book.objects.create(title="Чужой экземпляр", author="Автор")
    return Loan.objects.create(
        owner=other_member, book=book, reader=reader,
        issue_date=timezone.localdate(),
    )


@pytest.fixture
def signed_in_client(client, member):
    client.force_login(member)
    return client


@pytest.fixture
def loan_payload(book, reader):
    return {
        "book": book.pk, "reader": reader.pk,
        "issue_date": timezone.localdate().isoformat(),
    }
