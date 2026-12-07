from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from campus.oauth import configured, flow
from campus.accounts import CSRF, Register, TokenView, Me, Refresh, Logout
from campus.catalog import Buildings, Floors, Rooms, Equipments
from campus.views import Bookings, Members, health, statistics, organizers

router = DefaultRouter()
for name, view in [
    ("buildings", Buildings),
    ("floors", Floors),
    ("rooms", Rooms),
    ("equipment", Equipments),
    ("bookings", Bookings),
    ("admin/users", Members),
]:
    router.register(name, view, basename=name.replace("/", "-"))
api = [
    path("auth/providers/", configured),
    path("auth/oauth/<str:provider>/<str:step>/", flow),
    path("auth/csrf/", CSRF.as_view()),
    path("auth/register/", Register.as_view()),
    path("auth/me/", Me.as_view()),
    path("auth/login/", TokenView.as_view()),
    path("auth/refresh/", Refresh.as_view()),
    path("auth/logout/", Logout.as_view()),
    path("admin/statistics/", statistics),
    path("admin/organizers/", organizers),
    path("health/", health),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("swagger/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("", include(router.urls)),
]
urlpatterns = [path("api/v1/", include(api))]
