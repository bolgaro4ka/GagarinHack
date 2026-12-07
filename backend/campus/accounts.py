from drf_spectacular.utils import extend_schema
from .schema import CSRFData, Credentials, Access
from django.conf import settings
from django.middleware.csrf import get_token
from rest_framework import generics
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from .serializers import Registration, Profile

COOKIE = "campus_refresh"
PATH = "/api/v1/auth/"


def token_response(data):
    response = Response({"access": data["access"]})
    response.set_cookie(
        COOKIE,
        data["refresh"],
        max_age=86400,
        path=PATH,
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="Lax",
    )
    return response


class Register(generics.CreateAPIView):
    serializer_class = Registration
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class Me(generics.RetrieveUpdateAPIView):
    serializer_class = Profile
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


class CSRF(APIView):
    authentication_classes = []

    @extend_schema(responses=CSRFData)
    def get(self, request):
        return Response(
            {
                "csrf": get_token(request),
                "has_session": bool(request.COOKIES.get(COOKIE)),
            }
        )


class TokenView(APIView):
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
    operation = "login"

    def get_authenticate_header(self, request):
        return 'Bearer realm="campus"'

    @extend_schema(request=Credentials, responses=Access)
    def post(self, request):
        SessionAuthentication().enforce_csrf(request)
        try:
            if self.operation == "logout":
                if token := request.COOKIES.get(COOKIE):
                    try:
                        RefreshToken(token).blacklist()
                    except TokenError:
                        pass
                response = Response(status=204)
                response.delete_cookie(COOKIE, path=PATH, samesite="Lax")
                return response
            if self.operation == "refresh":
                serializer = TokenRefreshSerializer(
                    data={"refresh": request.COOKIES.get(COOKIE, "")}
                )
            else:
                serializer = TokenObtainPairSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            return token_response(serializer.validated_data)
        except TokenError as exc:
            raise InvalidToken(str(exc))


class Refresh(TokenView):
    operation = "refresh"

    @extend_schema(request=None, responses=Access)
    def post(self, request):
        return super().post(request)


class Logout(TokenView):
    operation = "logout"

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        return super().post(request)
