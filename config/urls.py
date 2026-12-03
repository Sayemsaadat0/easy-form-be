"""URL configuration for config project."""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    # OpenAPI schema + Swagger UI + ReDoc
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
    # Djoser endpoints: register, password reset, user me, etc.
    # /api/auth/users/...
    path("api/auth/", include("djoser.urls")),
    # SimpleJWT endpoints via Djoser: create, refresh, verify
    # /api/auth/jwt/create/, /api/auth/jwt/refresh/, /api/auth/jwt/verify/
    path("api/auth/", include("djoser.urls.jwt")),
    # Custom auth endpoints (logout / blacklist)
    path("api/auth/", include("apps.users.urls")),
]
