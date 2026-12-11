from datetime import timedelta

import pytest
from django.utils import timezone

from loans.forms import LoanForm
from loans.models import Loan


def test_new_loan_form_accepts_free_copy(loan_payload):
    form = LoanForm(loan_payload)
    assert form.is_valid(), form.errors
    assert form.cleaned_data["book"].pk == loan_payload["book"]


@pytest.mark.parametrize("value", ["", "2026-02-30", "yesterday"],
                         ids=["missing", "invalid", "past"])
def test_loan_form_rejects_invalid_issue_date(loan_payload, value):
    if value == "yesterday":
        value = (timezone.localdate() - timedelta(days=1)).isoformat()
    form = LoanForm({**loan_payload, "issue_date": value})
    assert not form.is_valid()
    assert form.has_error("issue_date")


def test_active_copy_is_blocked_then_freed_by_cancellation(loan, loan_payload):
    form = LoanForm(loan_payload)
    assert not form.is_valid()
    assert form.has_error("book")
    loan.status = Loan.Status.CANCELLED
    loan.save(update_fields=["status"])
    form = LoanForm(loan_payload)
    assert form.is_valid(), form.errors


def test_existing_loan_can_keep_its_date_and_copy(loan, loan_payload):
    loan.issue_date -= timedelta(days=1)
    loan.save(update_fields=["issue_date"])
    form = LoanForm(
        {**loan_payload, "issue_date": loan.issue_date.isoformat()},
        instance=loan,
    )
    assert form.is_valid(), form.errors
    assert form.save().pk == loan.pk
