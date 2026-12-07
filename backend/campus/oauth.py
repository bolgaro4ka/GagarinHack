import os
import uuid
from authlib.integrations.django_client import OAuth
from authlib.integrations.base_client.errors import OAuthError
from django.conf import settings
from django.db import transaction, IntegrityError
from django.http import Http404, JsonResponse
from django.shortcuts import redirect
from requests import RequestException, get
from rest_framework_simplejwt.tokens import RefreshToken
from .accounts import COOKIE, PATH
from .models import Identity, User

oauth = OAuth()
enabled = {}
providers = {
    "google": {
        "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration",
        "client_kwargs": {"scope": "openid email profile"},
    },
    "yandex": {
        "authorize_url": "https://oauth.yandex.ru/authorize",
        "access_token_url": "https://oauth.yandex.ru/token",
        "client_kwargs": {"scope": "login:info login:email"},
    },
}
for name, options in providers.items():
    client, secret, uri = (
        os.getenv(f"{name.upper()}_{key}")
        for key in ("CLIENT_ID", "CLIENT_SECRET", "REDIRECT_URI")
    )
    if client and secret and uri:
        oauth.register(name, client_id=client, client_secret=secret, **options)
        enabled[name] = uri


def configured(request):
    return JsonResponse(list(enabled), safe=False)


def flow(request, provider, step):
    if provider not in enabled or step not in ("start", "callback"):
        raise Http404
    client = oauth.create_client(provider)
    try:
        if step == "start":
            return client.authorize_redirect(request, enabled[provider])
        token = client.authorize_access_token(request)
        if provider == "google":
            info = token["userinfo"]
            subject = info["sub"]
        else:
            result = get(
                "https://login.yandex.ru/info",
                params={"format": "json"},
                headers={"Authorization": "OAuth " + token["access_token"]},
                timeout=10,
            )
            result.raise_for_status()
            info = result.json()
            subject = info["id"]
        if not subject:
            raise ValueError("Empty provider subject")
        try:
            with transaction.atomic():
                identity = (
                    Identity.objects.select_related("user")
                    .filter(provider=provider, subject=subject)
                    .first()
                )
                if identity is None:
                    user = User.objects.create_user(
                        username=provider + "_" + uuid.uuid4().hex,
                        email=info.get("email", info.get("default_email", "")),
                        first_name=info.get("given_name", info.get("first_name", ""))[
                            :150
                        ],
                    )
                    identity = Identity.objects.create(
                        user=user, provider=provider, subject=subject
                    )
        except IntegrityError:
            identity = Identity.objects.get(provider=provider, subject=subject)
        if not identity.user.is_active:
            return JsonResponse({"detail": "Аккаунт заблокирован."}, status=403)
        response = redirect("/account")
        response.set_cookie(
            COOKIE,
            str(RefreshToken.for_user(identity.user)),
            max_age=86400,
            path=PATH,
            httponly=True,
            samesite="Lax",
            secure=settings.SESSION_COOKIE_SECURE,
        )
        return response
    except (OAuthError, RequestException, KeyError, ValueError):
        return redirect("/login?oauth=failed")
