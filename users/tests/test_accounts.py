import re
from email import policy
from email.parser import BytesParser
from urllib.parse import urlsplit

import pytest
from django.urls import reverse

from users.forms import ProfileForm


def test_user_model_hashes_password(member, password):
    assert member.password != password
    assert member.check_password(password)
    assert not member.check_password("wrong")
    assert str(member) == member.username


@pytest.mark.django_db
def test_signup_creates_user_and_confirmation(client, django_user_model,
                                              password):
    response = client.post(reverse("users:signup"), {
        "username": "new_reader", "display_name": "Новый пользователь",
        "email": "new@example.test", "password1": password,
        "password2": password, "is_staff": True, "is_superuser": True,
    })
    assert response.status_code == 302
    assert response.url == reverse("users:signup_done")
    assert client.get(response.url).status_code == 200
    user = django_user_model.objects.get(username="new_reader")
    assert str(user) == "Новый пользователь"
    assert user.check_password(password)
    assert not user.is_staff and not user.is_superuser


@pytest.mark.parametrize("field,value,error", [
    ("username", "librarian", "unique"),
    ("display_name", "Читатель\x01", None),
    ("email", "invalid", "invalid"),
    ("password2", "different", "password_mismatch"),
])
def test_signup_validation(client, member, django_user_model, password,
                           field, value, error):
    data = {
        "username": "new_reader", "display_name": "Читатель",
        "email": "new@example.test", "password1": password,
        "password2": password,
    }
    response = client.post(reverse("users:signup"), {**data, field: value})
    assert response.status_code == 200
    assert response.context["form"].has_error(field, error)
    assert django_user_model.objects.get() == member


def test_login_and_post_logout(client, member, password):
    assert client.post(reverse("users:login"), {
        "username": member.username, "password": "wrong",
    }).status_code == 200
    assert "_auth_user_id" not in client.session
    response = client.post(reverse("users:login"), {
        "username": member.username, "password": password,
    })
    assert response.url == reverse("loans:list")
    assert client.session["_auth_user_id"] == str(member.pk)
    logout = reverse("users:logout")
    assert client.get(logout).status_code == 405
    assert client.post(logout).url == reverse("homepage:index")
    assert "_auth_user_id" not in client.session


def test_profile_only_edits_signed_in_account(
    signed_in_client, member, other_member,
):
    url = reverse("users:profile")
    assert "username" not in signed_in_client.get(url).context["form"].fields
    response = signed_in_client.post(url, {
        "display_name": "Имя профиля", "email": "updated@example.test",
        "id": other_member.pk, "username": "changed", "is_staff": True,
    })
    assert response.url == url
    member.refresh_from_db()
    other_member.refresh_from_db()
    assert member.email == "updated@example.test"
    assert member.display_name == "Имя профиля"
    assert member.username == "librarian"
    assert not member.is_staff
    assert other_member.display_name == ""


def test_profile_requires_login(client):
    url = reverse("users:profile")
    assert client.get(url).url == f"{reverse('users:login')}?next={url}"


def test_change_password_keeps_session(signed_in_client, member, password):
    replacement = "Changed-Book-Password-7$"
    response = signed_in_client.post(reverse("users:password_change"), {
        "old_password": password, "new_password1": replacement,
        "new_password2": replacement,
    })
    assert response.url == reverse("users:password_change_done")
    assert signed_in_client.get(reverse("users:profile")).status_code == 200
    member.refresh_from_db()
    assert member.check_password(replacement)
    assert not member.check_password(password)


def test_password_reset_writes_email_and_token_is_single_use(
    client, member, settings, tmp_path,
):
    settings.EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    settings.EMAIL_FILE_PATH = tmp_path
    reset_url = reverse("users:password_reset")
    response = client.post(reset_url, {"email": "unlisted@example.test"})
    assert response.url == reverse("users:password_reset_done")
    assert not list(tmp_path.iterdir())
    response = client.post(reset_url, {"email": member.email})
    assert response.url == reverse("users:password_reset_done")
    [email_file] = tmp_path.iterdir()
    message = BytesParser(policy=policy.default).parsebytes(
        email_file.read_bytes(),
    )
    assert message["To"] == member.email
    match = re.search(r"http://testserver\S+", message.get_content())
    token_url = urlsplit(match.group()).path
    response = client.get(token_url)
    assert response.status_code == 302
    assert response.url.endswith("/set-password/")
    replacement = "Reset-Book-Password-8#"
    response = client.post(response.url, {
        "new_password1": replacement, "new_password2": replacement,
    })
    assert response.url == reverse("users:password_reset_complete")
    member.refresh_from_db()
    assert member.check_password(replacement)
    assert client.get(token_url).context["validlink"] is False


def test_profile_save_preserves_concurrent_account_changes(
    signed_in_client, member, django_user_model, monkeypatch,
):
    original_save = ProfileForm.save

    def save_with_concurrent_staff_update(form, *args, **kwargs):
        django_user_model.objects.filter(pk=member.pk).update(is_staff=True)
        return original_save(form, *args, **kwargs)

    monkeypatch.setattr(ProfileForm, "save", save_with_concurrent_staff_update)
    response = signed_in_client.post(reverse("users:profile"), {
        "display_name": "Обновлённое имя", "email": member.email,
    })
    assert response.status_code == 302
    member.refresh_from_db()
    assert member.display_name == "Обновлённое имя"
    assert member.is_staff
