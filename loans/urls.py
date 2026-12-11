from django.urls import path

from . import views

app_name = "loans"

urlpatterns = [
    path("", views.LoanListView.as_view(), name="list"),
    path("overdue/", views.overdue, name="overdue"),
    path("readers/", views.readers, name="readers"),
    path("statistics/", views.statistics, name="statistics"),
    path("new/", views.LoanCreateView.as_view(), name="create"),
    path("<int:loan_id>/", views.LoanDetailView.as_view(), name="detail"),
    path("<int:loan_id>/edit/", views.LoanUpdateView.as_view(), name="edit"),
    path("<int:loan_id>/cancel/", views.cancel_loan, name="cancel"),
]
