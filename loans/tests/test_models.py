from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction

from books.models import Book
from loans.models import Loan


def test_loan_relationships_and_label(loan, book, member, reader):
    assert loan.book == book
    assert loan.reader == reader
    assert loan.owner == member
    assert str(loan) == f"Выдача №{loan.pk} — {book.title} — {book.author}"
    assert list(member.loans.all()) == [loan]
    assert loan.due_date == loan.issue_date + timedelta(days=14)


def test_queryset_status_date_and_owner(loan, other_loan, member, reader):
    cancelled = Loan.objects.create(
        book=loan.book, reader=reader, owner=member,
        issue_date=loan.issue_date,
        status=Loan.Status.CANCELLED,
    )
    returned = Loan.objects.create(
        book=Book.objects.create(title="Возвращённая книга", author="Автор"),
        reader=reader, owner=member, issue_date=loan.issue_date,
        return_date=loan.issue_date + timedelta(days=1),
        status=Loan.Status.COMPLETED,
    )
    owned = Loan.objects.owned_by(member)
    assert list(owned.active()) == [loan]
    assert list(owned.cancelled()) == [cancelled]
    assert list(owned.completed()) == [returned]
    assert set(owned.blocking_on(loan.issue_date)) == {loan, returned}
    assert list(owned.blocking_on(returned.return_date)) == [loan]
    assert other_loan not in owned


def test_database_rejects_two_active_loans_for_same_copy(loan, other_member):
    with pytest.raises(IntegrityError), transaction.atomic():
        Loan.objects.create(
            book=loan.book, reader=loan.reader, owner=other_member,
            issue_date=loan.issue_date,
        )
    assert list(loan.book.loans.all()) == [loan]


def test_deleting_owner_preserves_loan_history(loan, member):
    member.delete()
    loan.refresh_from_db()
    assert loan.owner_id is None
    assert loan.status == Loan.Status.ACTIVE
