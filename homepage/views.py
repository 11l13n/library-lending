from django.shortcuts import render
from django.views.generic import TemplateView

from library.mixins import DataMixin


class HomePageView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    page_title = "Главная"


def page_not_found(request, exception):
    return render(request, "homepage/404.html", status=404)
