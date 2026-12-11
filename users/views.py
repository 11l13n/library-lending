from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from .forms import ProfileForm, SignUpForm


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "users/account_form.html"
    success_url = reverse_lazy("users:signup_done")
    extra_context = {"title": "Регистрация", "submit_label": "Создать аккаунт"}


class ProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/account_form.html"
    success_url = reverse_lazy("users:profile")
    extra_context = {
        "title": "Мой профиль", "submit_label": "Сохранить", "profile": True,
    }

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.save(update_fields=form.fields)
        return HttpResponseRedirect(self.get_success_url())
