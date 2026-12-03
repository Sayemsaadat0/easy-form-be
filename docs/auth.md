# Tutorial: Build the Authentication System (Django + Djoser + JWT)

This tutorial explains **exactly how this project's authentication system was built**, step by step.
If you have never built auth before, follow every section in order. By the end you will have:

- Email-based registration and login
- JWT access + refresh tokens
- Token refresh, verify, and logout (blacklist)
- Password change and password reset
- A protected “current user” endpoint

**Stack used in this project:**

| Piece | Package | Role |
|-------|---------|------|
| Web framework | Django | Base app, ORM, admin |
| API layer | djangorestframework (DRF) | JSON API endpoints |
| Auth endpoints | djoser | Ready-made register / password / me endpoints |
| JWT tokens | djangorestframework-simplejwt | Access + refresh tokens |
| CORS | django-cors-headers | Let a frontend call the API |
| Env vars | python-dotenv | Load `.env` settings |

> **Prerequisites:** Python 3.10+, basic terminal use, and a fresh Django project
> (see `docs/setup.md` if you need to create one from scratch).

---

## How JWT auth works (2-minute theory)

1. User **registers** (email + password) → account is stored with a **hashed** password.
2. User **logs in** → server checks the password and returns two tokens:
   - **Access token** (short-lived, e.g. 15 minutes) — send it on every protected request.
   - **Refresh token** (long-lived, e.g. 7 days) — used only to get a new access token.
3. Protected endpoints check: `Authorization: Bearer <access token>`.
4. When the access token expires, the client sends the **refresh token** to get a new pair.
5. **Logout** blacklists the refresh token so it can no longer be used.

Djoser provides the user endpoints. SimpleJWT provides the token endpoints.
We wire them together in settings and URLs.

---

## Project layout (what we will create)

```
easy-form-be/
├── apps/
│   ├── __init__.py
│   └── users/
│       ├── __init__.py
│       ├── apps.py           # App config (name = apps.users)
│       ├── managers.py       # create_user / create_superuser (email-based)
│       ├── models.py         # Custom User model
│       ├── serializers.py    # Register + profile serializers
│       ├── views.py          # Logout (blacklist refresh token)
│       ├── urls.py           # /api/auth/logout/
│       ├── admin.py          # Admin panel for custom User
│       └── migrations/
│           └── 0001_initial.py
├── config/
│   ├── settings.py           # INSTALLED_APPS, JWT, Djoser, CORS
│   └── urls.py               # Mount /api/auth/ routes
├── requirements.txt
├── .env.example
└── docs/
    ├── setup.md
    └── auth.md               # ← this file
```

---

## Step 1 — Install packages

Activate your virtual environment, then install:

### macOS / Linux

```bash
source .venv/bin/activate
pip install djangorestframework djoser djangorestframework-simplejwt django-cors-headers python-dotenv
```

### Windows (PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
pip install djangorestframework djoser djangorestframework-simplejwt django-cors-headers python-dotenv
```

Save them so others can reinstall:

```bash
pip freeze > requirements.txt
```

This project pins these versions in `requirements.txt`:

```
Django==6.1.4
djangorestframework==3.18.3
djoser==2.3.5
djangorestframework-simplejwt==5.5.1
django-cors-headers==4.9.0
python-dotenv==1.2.4
```

---

## Step 2 — Create the `users` app folder structure

We keep apps under an `apps/` package so the project stays tidy as it grows.

```bash
mkdir -p apps/users
touch apps/__init__.py
touch apps/users/__init__.py
```

Create these empty files (you will fill them in later steps):

```bash
touch apps/users/apps.py
touch apps/users/managers.py
touch apps/users/models.py
touch apps/users/serializers.py
touch apps/users/views.py
touch apps/users/urls.py
touch apps/users/admin.py
mkdir -p apps/users/migrations
touch apps/users/migrations/__init__.py
```

### `apps/users/apps.py`

Tells Django the app’s import path is `apps.users` but the short label is `users`
(so `AUTH_USER_MODEL = "users.User"` works).

```python
from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.users"
    label = "users"
    verbose_name = "Users"
```

---

## Step 3 — Custom user manager (why it’s needed)

Django’s default `create_user()` expects a **username**.  
This project logs in with **email only**, so the default manager breaks registration
with: `create_user() missing 1 required positional argument: 'username'`.

Fix: write your own manager.

### `apps/users/managers.py`

```python
from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    """User manager where email is the unique identifier."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)  # hashes the password — never store plain text
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)
```

**What this does:**

- `create_user` — used by registration; requires email; hashes password.
- `create_superuser` — used by `createsuperuser`; forces staff + superuser flags.

---

## Step 4 — Custom User model

### `apps/users/models.py`

```python
from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.users.managers import UserManager


class User(AbstractUser):
    """Custom user model that authenticates with email instead of username."""

    email = models.EmailField(unique=True, max_length=255)
    username = None              # remove username field entirely

    USERNAME_FIELD = "email"     # login with email
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    class Meta:
        db_table = "users"
        verbose_name = "user"
        verbose_name_plural = "users"
        ordering = ("-date_joined",)

    def __str__(self) -> str:
        return self.email
```

**Key lines explained:**

| Line | Meaning |
|------|---------|
| `AbstractUser` | Keeps password hashing, groups, permissions, `is_staff`, etc. |
| `username = None` | Drops the username column; email is enough. |
| `USERNAME_FIELD = "email"` | Django and Djoser treat email as the login field. |
| `objects = UserManager()` | Uses your email-based manager from Step 3. |

> **Important:** Set `AUTH_USER_MODEL` (Step 7) **before** you run migrations the first time.
> Changing it later on a live database is painful. This project was set up early on a fresh DB.

---

## Step 5 — Serializers (shape of request/response JSON)

Djoser already ships base serializers. We subclass them so **our** fields
(`first_name`, `last_name`, password confirmation) are used.

### `apps/users/serializers.py`

```python
from djoser.serializers import UserCreateSerializer as BaseUserCreateSerializer
from djoser.serializers import UserSerializer as BaseUserSerializer
from rest_framework import serializers


class UserCreateSerializer(BaseUserCreateSerializer):
    """POST /api/auth/users/ — register a new user."""

    class Meta(BaseUserCreateSerializer.Meta):
        model = BaseUserCreateSerializer.Meta.model
        fields = ("id", "email", "first_name", "last_name", "password")
        read_only_fields = ("id",)


class UserCreatePasswordRetypeSerializer(UserCreateSerializer):
    """Same as above, but also requires re_password (must match password)."""

    default_error_messages = {
        "password_mismatch": "The two password fields didn't match.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["re_password"] = serializers.CharField(
            style={"input_type": "password"}
        )

    def validate(self, attrs):
        self.fields.pop("re_password", None)
        re_password = attrs.pop("re_password")
        attrs = super().validate(attrs)   # runs Django password validators
        if attrs["password"] != re_password:
            self.fail("password_mismatch")
        return attrs


class UserSerializer(BaseUserSerializer):
    """GET/PATCH /api/auth/users/me/ — current user profile."""

    class Meta(BaseUserSerializer.Meta):
        model = BaseUserSerializer.Meta.model
        fields = ("id", "email", "first_name", "last_name", "date_joined")
        read_only_fields = ("id", "email", "date_joined")
```

**How registration validation works:**

1. Client sends `password` **and** `re_password`.
2. `super().validate()` runs Django’s password validators (min length, common password, etc.).
3. If the two passwords differ → HTTP 400 with  
   `{"non_field_errors": ["The two password fields didn't match."]}`.

---

## Step 6 — Logout view (blacklist the refresh token)

JWT is stateless, so “logout” means: **mark the refresh token as unusable**.
That requires SimpleJWT’s blacklist app (added in Step 7).

### `apps/users/views.py`

```python
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken


class LogoutView(APIView):
    """Blacklist the provided refresh token to invalidate the session."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": 'Field "refresh" is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response(
                {"detail": "Token is invalid or already blacklisted."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"detail": "Successfully logged out."},
            status=status.HTTP_205_RESET_CONTENT,
        )
```

**Flow:**

1. Client must be logged in (`IsAuthenticated` + valid access token).
2. Client sends `{"refresh": "<refresh token>"}`.
3. Server blacklists it → later `jwt/refresh/` with that token returns **401**.

### `apps/users/urls.py`

```python
from django.urls import path

from apps.users.views import LogoutView

app_name = "users"

urlpatterns = [
    path("logout/", LogoutView.as_view(), name="logout"),
]
```

---

## Step 7 — Wire everything in `config/settings.py`

Open `config/settings.py` and add the sections below.

### 7.1 Imports (top of file)

```python
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
```

### 7.2 Register apps

Append third-party + local apps to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "djoser",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",  # required for logout blacklist
    "corsheaders",
    # Local
    "apps.users",
]
```

Add CORS middleware **right after** `SecurityMiddleware`:

```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",   # ← add here
    "django.contrib.sessions.middleware.SessionMiddleware",
    # ... rest unchanged ...
]
```

### 7.3 Tell Django about the custom user model

```python
AUTH_USER_MODEL = "users.User"
```

Format: `"<app_label>.<ModelName>"`.  
App label is `users` (from `UsersConfig.label`), model is `User`.

### 7.4 Django REST Framework defaults

```python
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/minute",
        "user": "120/minute",
    },
}
```

**Meaning:**

- Every request expects `Authorization: Bearer <access>` unless the endpoint allows anonymous.
- Throttling slows brute-force attacks (30 req/min for guests, 120 for logged-in users).

### 7.5 JWT settings (SimpleJWT)

```python
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=int(os.getenv("ACCESS_TOKEN_LIFETIME_MINUTES", "15"))
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=int(os.getenv("REFRESH_TOKEN_LIFETIME_DAYS", "7"))
    ),
    "ROTATE_REFRESH_TOKENS": True,       # new refresh token on every refresh
    "BLACKLIST_AFTER_ROTATION": True,    # old refresh token becomes invalid
    "UPDATE_LAST_LOGIN": False,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,           # signs tokens with Django's secret key
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    "TOKEN_TYPE_CLAIM": "token_type",
    "JTI_CLAIM": "jti",
}
```

| Setting | Why it matters |
|---------|----------------|
| `ROTATE_REFRESH_TOKENS` | Refreshing returns a **new** refresh token (harder to steal). |
| `BLACKLIST_AFTER_ROTATION` | Old refresh token is burned after use. |
| `AUTH_HEADER_TYPES` | Client must send `Bearer ...`, not `Token ...`. |

### 7.6 Djoser settings (the auth API behavior)

```python
DJOSER = {
    "LOGIN_FIELD": "email",
    "TOKEN_MODEL": None,                 # JWT only — disable DRF authtoken
    "USER_CREATE_PASSWORD_RETYPE": True,  # register needs re_password
    "USER_CREATE_PASSWORD_RECONFIRM": True,
    "SET_PASSWORD_RETYPE": True,          # set_password needs re_new_password
    "PASSWORD_RESET_CONFIRM_RETYPE": True,
    "SET_USERNAME_RETYPE": True,
    "SEND_ACTIVATION_EMAIL": False,       # set True in production + real email
    "SEND_CONFIRMATION_EMAIL": False,
    "PASSWORD_CHANGED_EMAIL_CONFIRMATION": False,
    "USERNAME_CHANGED_EMAIL_CONFIRMATION": False,
    "PASSWORD_RESET_SHOW_EMAIL_CONFIRMATION": True,
    "ACTIVATION_URL": "activate/{uid}/{token}",
    "PASSWORD_RESET_CONFIRM_URL": "password/reset/{uid}/{token}",
    "USERNAME_RESET_CONFIRM_URL": "username/reset/{uid}/{token}",
    "HIDE_USERS": True,                   # users can't list everyone
    "SERIALIZERS": {
        "user_create": "apps.users.serializers.UserCreateSerializer",
        "user_create_password_retype": (
            "apps.users.serializers.UserCreatePasswordRetypeSerializer"
        ),
        "user": "apps.users.serializers.UserSerializer",
        "current_user": "apps.users.serializers.UserSerializer",
        "token": "djoser.serializers.TokenSerializer",
        "token_create": "djoser.serializers.TokenCreateSerializer",
    },
    "PERMISSIONS": {
        "user_create": ["rest_framework.permissions.AllowAny"],
        "activation": ["rest_framework.permissions.AllowAny"],
        "password_reset": ["rest_framework.permissions.AllowAny"],
        "password_reset_confirm": ["rest_framework.permissions.AllowAny"],
        "set_password": ["djoser.permissions.CurrentUserOrAdmin"],
        "user": ["djoser.permissions.CurrentUserOrAdmin"],
        "user_list": ["djoser.permissions.CurrentUserOrAdmin"],
        "token_create": ["rest_framework.permissions.AllowAny"],
        "token_destroy": ["rest_framework.permissions.IsAuthenticated"],
    },
}
```

**Critical gotcha in Djoser 2.3.x:**  
The view checks **`USER_CREATE_PASSWORD_RETYPE`** (not only `RECONFIRM`).
If you only set `RECONFIRM`, registration will **ignore** `re_password` and accept mismatched passwords. Set **both**.

`TOKEN_MODEL: None` means we do **not** use DRF’s database tokens — only JWT.

### 7.7 CORS (frontend on another port)

```python
CORS_ALLOW_ALL_ORIGINS = DEBUG   # open in dev; False in production
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
```

### 7.8 Email (dev = print to terminal)

```python
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend",
)
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "noreply@example.com")
```

With the console backend, password-reset emails appear in the `runserver` terminal.

---

## Step 8 — Mount URLs in `config/urls.py`

Replace the file with:

```python
"""URL configuration for config project."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Djoser: register, password reset, me, activation, ...
    path("api/auth/", include("djoser.urls")),
    # SimpleJWT via Djoser: create, refresh, verify
    path("api/auth/", include("djoser.urls.jwt")),
    # Custom: logout
    path("api/auth/", include("apps.users.urls")),
]
```

**Resulting routes:**

```
POST   /api/auth/users/                     register
POST   /api/auth/jwt/create/                login → {access, refresh}
POST   /api/auth/jwt/refresh/               refresh tokens
POST   /api/auth/jwt/verify/                verify a token
GET    /api/auth/users/me/                  current user
POST   /api/auth/users/set_password/        change password
POST   /api/auth/users/reset_password/      request reset email
POST   /api/auth/users/reset_password_confirm/  complete reset
POST   /api/auth/logout/                    blacklist refresh token
POST   /api/auth/users/activation/          activate account (if enabled)
```

---

## Step 9 — Admin panel for the custom user

Because there is no `username` field, Django’s default admin forms break.
Use custom forms.

### `apps/users/admin.py`

```python
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm as BaseUserChangeForm
from django.contrib.auth.forms import UserCreationForm as BaseUserCreationForm

from apps.users.models import User


class UserCreationForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ("email",)


class UserChangeForm(BaseUserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = UserCreationForm
    form = UserChangeForm
    list_display = ("email", "first_name", "last_name", "is_staff", "is_active")
    search_fields = ("email", "first_name", "last_name")
    ordering = ("email",)
    filter_horizontal = ("groups", "user_permissions")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )
```

---

## Step 10 — Environment file (optional but recommended)

Copy the example:

```bash
cp .env.example .env
```

### `.env.example`

```
SECRET_KEY=change-me-to-a-long-random-string
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

ACCESS_TOKEN_LIFETIME_MINUTES=15
REFRESH_TOKEN_LIFETIME_DAYS=7

CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=noreply@example.com
```

`.env` is gitignored so secrets stay out of the repository.

---

## Step 11 — Migrate the database

If this is a **brand-new** project (no production data yet), the cleanest path
when introducing a custom user model is to recreate the SQLite DB:

```bash
# macOS / Linux
rm -f db.sqlite3

# Windows (PowerShell)
Remove-Item db.sqlite3 -Force
```

Then:

```bash
python manage.py makemigrations users
python manage.py migrate
python manage.py check
```

You should see `users.0001_initial` and `token_blacklist.*` applied, and  
`System check identified no issues`.

Create an admin login:

```bash
python manage.py createsuperuser
# enter email + password when prompted
```

---

## Step 12 — Run the server

```bash
python manage.py runserver
```

Open:

- API browsable root: `http://127.0.0.1:8000/api/auth/`
- Admin: `http://127.0.0.1:8000/admin/`

---

## Step 13 — Test every endpoint (copy-paste)

Use a terminal. Examples use `curl`; any HTTP client (Postman, httpie, fetch) works.

Base URL: `http://127.0.0.1:8000/api/auth`

### 13.1 Register

```bash
curl -X POST http://127.0.0.1:8000/api/auth/users/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "password": "Str0ngP@ssw0rd!",
    "re_password": "Str0ngP@ssw0rd!"
  }'
```

**Success (201):**

```json
{"id": 1, "email": "john@example.com", "first_name": "John", "last_name": "Doe"}
```

**Mismatched passwords (400):**

```json
{"non_field_errors": ["The two password fields didn't match."]}
```

### 13.2 Login (obtain JWT pair)

```bash
curl -X POST http://127.0.0.1:8000/api/auth/jwt/create/ \
  -H "Content-Type: application/json" \
  -d '{"email": "john@example.com", "password": "Str0ngP@ssw0rd!"}'
```

**Success (200):**

```json
{
  "refresh": "eyJhbGciOiJIUzI1NiIs...",
  "access": "eyJhbGciOiJIUzI1NiIs..."
}
```

Save both tokens (e.g. in shell variables for the next commands):

```bash
ACCESS="paste_access_token_here"
REFRESH="paste_refresh_token_here"
```

### 13.3 Current user (protected)

```bash
curl http://127.0.0.1:8000/api/auth/users/me/ \
  -H "Authorization: Bearer $ACCESS"
```

**Success (200):**

```json
{
  "id": 1,
  "email": "john@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "date_joined": "2026-12-03T07:18:45.427816Z"
}
```

Without the header → **401** `{"detail":"Authentication credentials were not provided."}`

### 13.4 Refresh tokens (rotation)

```bash
curl -X POST http://127.0.0.1:8000/api/auth/jwt/refresh/ \
  -H "Content-Type: application/json" \
  -d "{\"refresh\": \"$REFRESH\"}"
```

**Success (200):** returns a **new** `access` and (because rotation is on) a **new** `refresh`.
Store the new refresh token — the old one is now blacklisted.

### 13.5 Verify a token

```bash
curl -X POST http://127.0.0.1:8000/api/auth/jwt/verify/ \
  -H "Content-Type: application/json" \
  -d "{\"token\": \"$ACCESS\"}"
```

Valid token → `{}` (empty body, HTTP 200).  
Expired/invalid → 401.

### 13.6 Change password

```bash
curl -X POST http://127.0.0.1:8000/api/auth/users/set_password/ \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d '{
    "current_password": "Str0ngP@ssw0rd!",
    "new_password": "N3wStr0ngP@ss!",
    "re_new_password": "N3wStr0ngP@ss!"
  }'
```

**Success:** HTTP **204** (no body).  
Log in again with the new password.

### 13.7 Request password reset (email printed in console)

```bash
curl -X POST http://127.0.0.1:8000/api/auth/users/reset_password/ \
  -H "Content-Type: application/json" \
  -d '{"email": "john@example.com"}'
```

**Success:** HTTP **204**.  
Check the terminal running `runserver` — you will see a link like:

```
http://127.0.0.1:8000/password/reset/<uid>/<token>
```

Confirm with:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/users/reset_password_confirm/ \
  -H "Content-Type: application/json" \
  -d '{
    "uid": "paste_uid",
    "token": "paste_token",
    "new_password": "BrandNewP@ss1!",
    "re_new_password": "BrandNewP@ss1!"
  }'
```

### 13.8 Logout (blacklist refresh)

```bash
curl -X POST http://127.0.0.1:8000/api/auth/logout/ \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d "{\"refresh\": \"$REFRESH\"}"
```

**Success (205):**

```json
{"detail": "Successfully logged out."}
```

Try refreshing with the same refresh token → **401**  
`{"detail":"Token is blacklisted","code":"token_not_valid"}`

---

## Endpoint cheat sheet

| Method | Path | Auth | Body highlights |
|--------|------|------|-----------------|
| POST | `/api/auth/users/` | Public | `email`, `password`, `re_password`, `first_name`, `last_name` |
| POST | `/api/auth/jwt/create/` | Public | `email`, `password` |
| POST | `/api/auth/jwt/refresh/` | Public | `refresh` |
| POST | `/api/auth/jwt/verify/` | Public | `token` |
| GET/PATCH | `/api/auth/users/me/` | Bearer | profile fields |
| POST | `/api/auth/users/set_password/` | Bearer | `current_password`, `new_password`, `re_new_password` |
| POST | `/api/auth/users/reset_password/` | Public | `email` |
| POST | `/api/auth/users/reset_password_confirm/` | Public | `uid`, `token`, `new_password`, `re_new_password` |
| POST | `/api/auth/logout/` | Bearer | `refresh` |
| POST | `/api/auth/users/activation/` | Public | `uid`, `token` (if activation enabled) |

Frontend header on protected calls:

```http
Authorization: Bearer <access_token>
Content-Type: application/json
```

---

## Authorization (permissions) in short

This project uses two layers:

1. **Authentication** — *who are you?*  
   JWT access token on the `Authorization` header.

2. **Authorization** — *are you allowed?*  
   - Public endpoints: register, login, reset password (`AllowAny`).  
   - Profile / change password: must be the same user (`CurrentUserOrAdmin`).  
   - Global DRF default: `IsAuthenticated` for everything else.

In your own view:

```python
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

class SecretView(APIView):
    permission_classes = (IsAuthenticated,)
```

Only requests with a valid access token can enter.

---

## Common problems & fixes

| Symptom | Cause | Fix |
|---------|-------|-----|
| `create_user() missing ... 'username'` | Default manager still expects username | Add `UserManager` and set `objects = UserManager()` |
| Registration ignores `re_password` | Djoser checks `USER_CREATE_PASSWORD_RETYPE` | Set `"USER_CREATE_PASSWORD_RETYPE": True` (and `RECONFIRM`) |
| 401 on all protected routes | Missing/invalid `Authorization` header | Send `Authorization: Bearer <access>` |
| 401 on refresh after logout | Refresh token blacklisted (expected) | Log in again for a new pair |
| `AUTH_USER_MODEL` errors after migrate | Model changed after other migrations | Fresh DB on a new project: delete `db.sqlite3`, `makemigrations`, `migrate` |
| CORS error in browser | Frontend origin not allowed | Set `CORS_ALLOWED_ORIGINS` or `CORS_ALLOW_ALL_ORIGINS = True` in DEBUG |
| Password reset email missing | Console backend only prints to terminal | Read `runserver` logs; configure SMTP for production |
| `token/login/` 404 | DRF authtoken app disabled on purpose | Use `/api/auth/jwt/create/` instead |

---

## Going to production (checklist)

- [ ] `DEBUG = False`
- [ ] Strong unique `SECRET_KEY` in `.env` (never commit it)
- [ ] Real `ALLOWED_HOSTS`
- [ ] `CORS_ALLOW_ALL_ORIGINS = False` + explicit `CORS_ALLOWED_ORIGINS`
- [ ] SMTP (or SendGrid/Mailgun) instead of console `EMAIL_BACKEND`
- [ ] Set `SEND_ACTIVATION_EMAIL = True` if you want email verification
- [ ] HTTPS; consider shorter access-token lifetime
- [ ] Move `SECRET_KEY` / passwords out of source control

---

## What you built (summary)

1. **Custom User** — email login, no username, custom manager.  
2. **Serializers** — register with password confirmation, profile read/update.  
3. **Settings** — DRF + SimpleJWT + Djoser + CORS + console email.  
4. **URLs** — all auth routes under `/api/auth/`.  
5. **Logout** — blacklists refresh tokens for real session termination.  
6. **Admin** — works with the email-only user model.  
7. **Verified flow** — register → login → me → refresh → verify → set password → reset password → logout.

You now have the same authentication system as this project, built from first principles.
