"""Страницы выдач, читателей и статистики."""

from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F, Max, Q, Sum, Value
from django.db.models.functions import Coalesce, Round, TruncMonth
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from books.models import Book, Casefold
from library.mixins import DataMixin
from models.loans import FINE_PER_DAY
from utils import parse_iso_date

from .forms import LOAN_SORTS, LoanFilterForm, LoanForm
from .models import Loan, Reader, days_between, overdue_days_expression


class LoanListView(LoginRequiredMixin, DataMixin, ListView):
    template_name = "loans/loan_list.html"
    context_object_name = "loans"
    page_title = "Выдачи"

    def get_queryset(self):
        self.filter_form = LoanFilterForm(self.request.GET or None)
        queryset = Loan.objects.owned_by(self.request.user)
        queryset = queryset.with_people_and_books()
        form = self.filter_form
        filters = form.cleaned_data if form.is_valid() else {}
        status = filters.get("status") or Loan.Status.ACTIVE
        if status == Loan.Status.COMPLETED:
            queryset = queryset.completed()
        elif status == Loan.Status.CANCELLED:
            queryset = queryset.cancelled()
        elif status != "all":
            queryset = queryset.active()

        issue_date = filters.get("date")
        book = filters.get("book")
        reader = filters.get("reader")
        if issue_date:
            queryset = queryset.filter(issue_date=issue_date)
        if book:
            queryset = queryset.alias(
                folded_book=Casefold("book__title"),
            ).filter(folded_book__contains=book.casefold())
        if reader:
            queryset = queryset.alias(
                folded_reader=Casefold("reader__name"),
                folded_ticket=Casefold("reader__ticket"),
            ).filter(
                Q(folded_reader__contains=reader.casefold())
                | Q(folded_ticket__contains=reader.casefold()),
            )
        if self.filter_form.errors:
            queryset = queryset.none()

        sort = filters.get("sort") or "oldest"
        return queryset.order_by(*LOAN_SORTS[sort][1])

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.filter_form, **kwargs)


class LoanFormMixin(LoginRequiredMixin, DataMixin):
    model = Loan
    form_class = LoanForm
    template_name = "loans/loan_form.html"
    http_method_names = ["get", "post"]

    def get_success_url(self):
        return reverse("loans:detail", args=[self.object.pk])

    def form_valid(self, form):
        try:
            with transaction.atomic():
                return self.save_loan(form)
        except IntegrityError:
            loan = form.instance
            conflict = Loan.objects.active().filter(book=loan.book)
            if not conflict.exclude(pk=loan.pk).exists():
                raise
            form.add_error("book", "Книга уже выдана на выбранный период.")
            return self.form_invalid(form)

    def save_loan(self, form):
        return super().form_valid(form)


class LoanCreateView(LoanFormMixin, CreateView):
    page_title = "Новая выдача"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

    def get_initial(self):
        return {**super().get_initial(), "issue_date": timezone.localdate()}


class LoanUpdateView(LoanFormMixin, UpdateView):
    pk_url_kwarg = "loan_id"
    page_title = "Редактирование выдачи"

    def get_queryset(self):
        return super().get_queryset().owned_by(self.request.user).active()

    def get_page_title(self):
        return f"{super().get_page_title()} №{self.object.pk}"

    def get_context_data(self, **kwargs):
        return super().get_context_data(loan_id=self.object.pk, **kwargs)

    def save_loan(self, form):
        loan = form.save(commit=False)
        saved = self.get_queryset().filter(pk=loan.pk).update(
            book=loan.book, reader=loan.reader, issue_date=loan.issue_date,
        )
        if not saved:
            raise Http404("Активная выдача не найдена.")
        return redirect(self.get_success_url())


class LoanDetailView(LoginRequiredMixin, DataMixin, DetailView):
    template_name = "loans/loan_detail.html"
    context_object_name = "loan"
    pk_url_kwarg = "loan_id"

    def get_queryset(self):
        queryset = Loan.objects.owned_by(self.request.user)
        return queryset.with_people_and_books().with_penalty(
            timezone.localdate(),
        )

    def get_page_title(self):
        return f"Выдача №{self.object.pk}"


@login_required
@require_POST
def cancel_loan(request, loan_id):
    owned = Loan.objects.owned_by(request.user)
    loan = get_object_or_404(owned, pk=loan_id)
    owned.active().filter(pk=loan.pk).update(
        status=Loan.Status.CANCELLED,
    )
    return redirect("loans:detail", loan_id=loan.pk)


@login_required
def overdue(request):
    check_date = parse_iso_date(request.GET.get("date"), timezone.localdate())
    owned = Loan.objects.owned_by(request.user)
    blocking = owned.blocking_on(check_date).with_people_and_books()
    loans_list = list(blocking.annotate(
        overdue_days=overdue_days_expression(
            Value(check_date), F("issue_date"),
        ),
        fine=F("overdue_days") * int(FINE_PER_DAY),
    ).filter(overdue_days__gt=0).order_by("-overdue_days", "id"))
    return render(request, "loans/overdue.html", {
        "loans": loans_list, "check_date": check_date,
        "total_fine": sum(loan.fine for loan in loans_list),
    })


@permission_required("loans.view_reader", raise_exception=True)
def readers(request):
    today = timezone.localdate()
    overdue_days = overdue_days_expression(
        Coalesce("loans__return_date", Value(today)), F("loans__issue_date"),
    )
    readers_list = Reader.objects.annotate(
        loans_count=Count("loans"),
        on_hands=Count("loans", filter=Q(loans__status=Loan.Status.ACTIVE)),
        fine=Sum(
            overdue_days, filter=~Q(loans__status=Loan.Status.CANCELLED),
            default=0,
        ) * int(FINE_PER_DAY),
    ).order_by("-loans_count", "name", "id").values(
        "id", "name", "ticket", "loans_count", "on_hands", "fine",
    )
    return render(request, "loans/readers.html", {"readers": readers_list})


def statistics(request):
    try:
        min_loans = max(int(request.GET.get("min", 2)), 0)
    except ValueError:
        min_loans = 2
    summary = Loan.objects.aggregate(
        loans_count=Count("pk"),
        issued_count=Count("pk", filter=Q(status=Loan.Status.ACTIVE)),
        completed_count=Count("pk", filter=Q(status=Loan.Status.COMPLETED)),
        cancelled_count=Count("pk", filter=Q(status=Loan.Status.CANCELLED)),
    )
    summary.update(books_count=Book.objects.count(),
                   readers_count=Reader.objects.count())
    durations = Loan.objects.completed().annotate(
        duration_days=days_between(F("return_date"), F("issue_date")),
    ).aggregate(avg_days=Round(Avg("duration_days"), 1),
                max_days=Max("duration_days"))
    popular_books = Book.objects.annotate(
        loans_count=Count("loans"),
    ).order_by("-loans_count", "title", "id")
    by_month = Loan.objects.annotate(month=TruncMonth("issue_date")).values(
        "month",
    ).annotate(loans_count=Count("pk")).order_by("month")
    can_view_readers = request.user.has_perm("loans.view_reader")
    active_readers = Reader.objects.none()
    if can_view_readers:
        active_readers = Reader.objects.annotate(
            loans_count=Count("loans"),
        ).filter(loans_count__gt=min_loans).order_by(
            "-loans_count", "id",
        ).values("name", "loans_count")
    popular_authors = Book.objects.values("author").annotate(
        loans_count=Count("loans"),
    ).filter(loans_count__gt=1).order_by("-loans_count", "author")
    return render(request, "loans/statistics.html", {
        "summary": summary, "durations": durations,
        "popular_books": popular_books, "by_month": by_month,
        "active_readers": active_readers, "min_loans": min_loans,
        "can_view_readers": can_view_readers,
        "popular_authors": popular_authors,
    })
