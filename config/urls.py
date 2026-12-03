"""URL configuration for config project."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Djoser endpoints: register, password reset, user me, etc.
    # /api/auth/users/...
    path("api/auth/", include("djoser.urls")),
    # SimpleJWT endpoints via Djoser: create, refresh, verify
    # /api/auth/jwt/create/, /api/auth/jwt/refresh/, /api/auth/jwt/verify/
    path("api/auth/", include("djoser.urls.jwt")),
    # Custom auth endpoints (logout / blacklist)
    path("api/auth/", include("apps.users.urls")),
]
