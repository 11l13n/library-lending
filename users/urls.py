from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from .views import ProfileView, SignUpView

app_name = "users"

urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("signup/done/", TemplateView.as_view(
        template_name="users/account_status.html",
        extra_context={
            "title": "Регистрация завершена", "login_link": True,
            "description": "Аккаунт создан. Теперь можно войти.",
        },
    ), name="signup_done"),
    path("login/", auth.LoginView.as_view(
        template_name="users/account_form.html",
        redirect_authenticated_user=True,
        extra_context={"login": True, "submit_label": "Войти"},
    ), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("password/change/", auth.PasswordChangeView.as_view(
        template_name="users/account_form.html",
        success_url=reverse_lazy("users:password_change_done"),
        extra_context={"submit_label": "Изменить пароль"},
    ), name="password_change"),
    path("password/change/done/", auth.PasswordChangeDoneView.as_view(
        template_name="users/account_status.html",
        extra_context={"description": "Новый пароль сохранён."},
    ), name="password_change_done"),
    path("password/reset/", auth.PasswordResetView.as_view(
        template_name="users/account_form.html",
        email_template_name="users/password_reset_email.txt",
        subject_template_name="users/password_reset_subject.txt",
        success_url=reverse_lazy("users:password_reset_done"),
        extra_context={"submit_label": "Отправить ссылку"},
    ), name="password_reset"),
    path("password/reset/done/", auth.PasswordResetDoneView.as_view(
        template_name="users/account_status.html",
        extra_context={
            "description": "Если адрес зарегистрирован, письмо со ссылкой "
                           "для сброса пароля будет отправлено.",
        },
    ), name="password_reset_done"),
    path("password/reset/complete/", auth.PasswordResetCompleteView.as_view(
        template_name="users/account_status.html",
        extra_context={
            "description": "Новый пароль сохранён. Теперь можно войти.",
            "login_link": True,
        },
    ), name="password_reset_complete"),
    path(
        "password/reset/<uidb64>/<token>/",
        auth.PasswordResetConfirmView.as_view(
            template_name="users/account_form.html",
            success_url=reverse_lazy("users:password_reset_complete"),
            extra_context={
                "reset_confirm": True, "submit_label": "Сохранить пароль",
            },
        ),
        name="password_reset_confirm",
    ),
]
