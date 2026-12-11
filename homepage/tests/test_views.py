from django.urls import resolve, reverse
from django.views.generic import TemplateView


def test_homepage_uses_template_view(client):
    url = reverse("homepage:index")
    assert url == "/"
    assert issubclass(resolve(url).func.view_class, TemplateView)
    response = client.get(url)
    assert response.status_code == 200
    assert response.context["page_title"] == "Главная"
    assert "homepage/index.html" in {item.name for item in response.templates}
