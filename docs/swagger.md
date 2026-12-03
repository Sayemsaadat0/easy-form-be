# Tutorial: Add Swagger / OpenAPI Docs with drf-spectacular

This guide shows how to add interactive API documentation to a **Django REST Framework** project the same way this project does it — using **drf-spectacular**.

By the end you will have:

- A raw **OpenAPI schema** at `/api/schema/`
- **Swagger UI** (interactive “try it out” docs) at `/api/docs/`
- **ReDoc** (read-only docs page) at `/api/redoc/`
- A global **Bearer JWT** security button in Swagger
- Custom **tags, summaries, and examples** on your endpoints

**What you already need:** a working Django project with Django REST Framework (DRF) installed and at least one API endpoint.  
If you are starting from zero, see `docs/setup.md` first — then come back here.

---

## What problem does this solve?

Without docs, frontend developers must guess your API:

- What URL do I call?
- What JSON do I send?
- Which fields are required?
- Do I need an `Authorization` header?

Swagger UI answers all of that automatically by reading your DRF views and serializers.

**How the pieces fit together:**

```
Your DRF views + serializers
        │
        ▼
 drf-spectacular  ──generates──►  OpenAPI schema (YAML/JSON)
        │
        ├── /api/schema/   → the schema file itself
        ├── /api/docs/     → Swagger UI (reads the schema)
        └── /api/redoc/    → ReDoc page (reads the schema)
```

---

## Step 1 — Install the package

Activate your virtual environment, then install **drf-spectacular**.

### macOS / Linux

```bash
source .venv/bin/activate
pip install drf-spectacular
```

### Windows (PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
pip install drf-spectacular
```

Pin it so the whole team uses the same version:

```bash
pip freeze | grep drf-spectacular >> requirements.txt
```

This project uses:

```
drf-spectacular==0.30.0
```

> **Note:** drf-spectacular is built for Django REST Framework.  
> Install `djangorestframework` first if your project does not have it yet:
> `pip install djangorestframework`

---

## Step 2 — Register the app in `settings.py`

Open `config/settings.py` (your project settings module).

### 2.1 Add to `INSTALLED_APPS`

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    # ... your other Django apps ...
    "rest_framework",
    # ... third-party apps ...
    "drf_spectacular",   # ← add this
]
```

Without this line, Django will not load drf-spectacular’s views or templates.

### 2.2 Point DRF at the spectacular schema class

Find `REST_FRAMEWORK` and add `DEFAULT_SCHEMA_CLASS`:

```python
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    # ... other DRF settings ...
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
```

**Why?**  
DRF ships with a basic schema generator. This line swaps it for drf-spectacular’s, which understands OpenAPI 3, tags, JWT, and modern request/response splitting.

---

## Step 3 — Configure `SPECTACULAR_SETTINGS`

Still in `settings.py`, add a dedicated block (this project places it right after `REST_FRAMEWORK`):

```python
# drf-spectacular (OpenAPI / Swagger)
SPECTACULAR_SETTINGS = {
    "TITLE": "Easy Form API",
    "DESCRIPTION": (
        "Authentication and authorization API for the Easy Form project. "
        "Register, log in with JWT, refresh/verify tokens, manage your "
        "password, and log out (blacklist refresh token)."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api",
    "TAGS": [
        {"name": "auth", "description": "JWT login, refresh, verify, logout"},
        {"name": "users", "description": "Registration, profile, password"},
    ],
    "SECURITY": [{"jwtAuth": []}],
    "SECURITY_DEFINITIONS": {
        "jwtAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Paste the access token from `/api/auth/jwt/create/`.",
        }
    },
}
```

### What each setting does

| Setting | Purpose |
|---------|---------|
| `TITLE` / `DESCRIPTION` / `VERSION` | Shown at the top of Swagger UI and ReDoc |
| `SERVE_INCLUDE_SCHEMA` | `False` = schema only at `/api/schema/`, not also at the docs root |
| `COMPONENT_SPLIT_REQUEST` | Separate request vs response schemas (clearer for clients) |
| `SCHEMA_PATH_PREFIX` | Only document paths starting with `/api` (skips admin, etc.) |
| `TAGS` | Named groups for endpoints (sidebar sections in Swagger) |
| `SECURITY_DEFINITIONS` | Declares **how** to authenticate — here: HTTP Bearer JWT |
| `SECURITY` | Applies that scheme as the default for documented endpoints |

> **Tip:** Change `TITLE` and `DESCRIPTION` to match *your* project.  
> The security definition name `jwtAuth` is arbitrary — you can call it anything, but keep it consistent with `SECURITY` and any `@extend_schema(auth=...)` usage.

---

## Step 4 — Add the three URL routes

Open your root `config/urls.py` and import the three spectacular views:

```python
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

    # Your API routes (example from this project)
    path("api/auth/", include("djoser.urls")),
    path("api/auth/", include("djoser.urls.jwt")),
    path("api/auth/", include("apps.users.urls")),
]
```

### Why `url_name="schema"`?

Swagger UI and ReDoc do not hard-code the schema URL. They look up the Django route named `schema`.  
If you rename `name="schema"`, update `url_name` to match — otherwise the UI loads but shows no endpoints.

### Routes you get

| URL | What it serves |
|-----|----------------|
| `/api/schema/` | Raw OpenAPI document (YAML by default) |
| `/api/docs/` | Swagger UI (interactive) |
| `/api/redoc/` | ReDoc (styled, read-only) |

---

## Step 5 — Run the server and open the docs

```bash
python manage.py runserver
```

Then visit:

| Page | URL |
|------|-----|
| **Swagger UI** | <http://127.0.0.1:8000/api/docs/> |
| **ReDoc** | <http://127.0.0.1:8000/api/redoc/> |
| **Schema** | <http://127.0.0.1:8000/api/schema/> |

You should see your API title, grouped endpoints, and request/response schemas.

If the page is empty or 404:

1. Confirm `drf_spectacular` is in `INSTALLED_APPS`.
2. Confirm the three `path(...)` entries exist in root `urls.py`.
3. Confirm `DEFAULT_SCHEMA_CLASS` is set.
4. Check the terminal for import errors after saving files.

---

## Step 6 — Generate the schema from the CLI (optional)

Besides the web route, you can export a schema file (useful for CI, codegen, or sharing):

```bash
python manage.py spectacular --file schema.yaml
```

Or as JSON:

```bash
python manage.py spectacular --format json --file schema.json
```

Useful flags:

```bash
# Fail the build if there are schema warnings
python manage.py spectacular --file schema.yaml --validate

# Print warnings to stderr while generating
python manage.py spectacular --file schema.yaml
```

In this project, generation runs clean with **no warnings**.

---

## Step 7 — Document custom endpoints with `@extend_schema`

DRF serializers are often enough for automatic docs. For **custom views** (plain `APIView` without a serializer), add `@extend_schema` so Swagger shows useful info.

This project’s logout endpoint (`apps/users/views.py`) is a full example:

```python
from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken


class LogoutView(APIView):
    """Blacklist the provided refresh token to invalidate the session."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["auth"],
        summary="Log out (blacklist refresh token)",
        description=(
            "Invalidates the given refresh token so it can no longer be used "
            "to obtain new access tokens. The client should discard both "
            "tokens after a successful logout."
        ),
        request={
            "application/json": {
                "type": "object",
                "required": ["refresh"],
                "properties": {
                    "refresh": {
                        "type": "string",
                        "description": "Refresh token issued at login or refresh.",
                    }
                },
            }
        },
        responses={
            status.HTTP_205_RESET_CONTENT: {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
                "example": {"detail": "Successfully logged out."},
            },
            status.HTTP_400_BAD_REQUEST: {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
                "examples": {
                    "missing_refresh": {
                        "value": {"detail": 'Field "refresh" is required.'}
                    },
                    "invalid_token": {
                        "value": {
                            "detail": "Token is invalid or already blacklisted."
                        }
                    },
                },
            },
            status.HTTP_401_UNAUTHORIZED: {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
                "example": {"detail": "Given token not valid for any token type"},
            },
        },
        examples=[
            OpenApiExample(
                "Logout success",
                value={"refresh": "eyJhbGciOiJIUzI1NiIs..."},
                request_only=True,
            ),
        ],
        auth={"jwtAuth": []},
    )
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

### Breaking the decorator down

| Argument | Role in Swagger UI |
|----------|--------------------|
| `tags` | Puts the endpoint under the **auth** section |
| `summary` | Short title on the endpoint row |
| `description` | Longer text when the endpoint is expanded |
| `request` | JSON body schema (field `refresh`, required) |
| `responses` | What each HTTP status returns (205, 400, 401) |
| `examples` | Sample request bodies developers can copy |
| `auth={"jwtAuth": []}` | Marks this endpoint as requiring the Bearer JWT scheme |

Restart the server (or rely on auto-reload), open `/api/docs/`, and you should see **Log out** under the **auth** tag with example payloads.

### Simpler annotation (when you have a serializer)

If your view uses a DRF serializer, you often only need:

```python
from drf_spectacular.utils import extend_schema

@extend_schema(
    tags=["users"],
    summary="Create a new account",
    description="Registers a user with email and password.",
)
def post(self, request, ...):
    ...
```

Request/response shapes are inferred from the serializer automatically.

---

## Step 8 — Try Swagger’s “Authorize” button (JWT)

Because you defined `jwtAuth` as HTTP Bearer:

1. Open <http://127.0.0.1:8000/api/docs/>.
2. Click **Authorize** (top right).
3. Enter an access token (from `POST /api/auth/jwt/create/` or your login endpoint).
4. Submit, then call a protected endpoint from Swagger — it sends  
   `Authorization: Bearer <token>` for you.

That is the same header your frontend or mobile app must send.

---

## How endpoints appear without extra code

For standard DRF **ViewSets** and **serializers** (including Djoser’s built-in views), drf-spectacular reads:

- URL path and HTTP methods
- Serializer fields, types, and required flags
- Status codes from the view
- Permission classes (for security hints)

You only add `@extend_schema` when:

- The view is a raw `APIView` with no serializer
- You want better summaries, tags, or examples
- The automatic schema is wrong or incomplete

---

## Recommended file touch-points (summary)

You only change **two files** for the base setup, plus optional view decorators:

```
config/
├── settings.py     # INSTALLED_APPS, DEFAULT_SCHEMA_CLASS, SPECTACULAR_SETTINGS
└── urls.py         # schema + swagger-ui + redoc routes

apps/
└── users/
    └── views.py    # optional @extend_schema on custom views
```

No separate schema file is required — the schema is generated on demand from your code.

---

## Common problems & fixes

| Symptom | Cause | Fix |
|---------|-------|-----|
| 404 on `/api/docs/` | Routes not added | Add the three `path(...)` entries in root `urls.py` |
| Empty docs / “no operations” | Schema class not set | Set `DEFAULT_SCHEMA_CLASS` in `REST_FRAMEWORK` |
| `ImportError: drf_spectacular` | App not registered | Add `"drf_spectacular"` to `INSTALLED_APPS` |
| Swagger loads but schema 404 | Wrong `url_name` | `SpectacularSwaggerView(url_name="schema")` must match `name="schema"` |
| Admin paths in the docs | No path filter | Set `"SCHEMA_PATH_PREFIX": r"/api"` |
| Custom endpoint missing details | No serializer | Decorate with `@extend_schema(...)` |
| JWT “Authorize” does nothing useful | No security definition | Add `SECURITY_DEFINITIONS` + `SECURITY` as in Step 3 |
| Warnings when generating schema | Ambiguous serializers | Run `python manage.py spectacular --validate` and fix messages |

---

## Production tips

- **Keep docs public only if you want them public.**  
  Protect `/api/docs/` and `/api/schema/` with your own permission or IP allow-list if the API is sensitive.
- **Export schema in CI:**

  ```bash
  python manage.py spectacular --file schema.yaml --validate
  ```

  Fail the pipeline on warnings so docs stay accurate.
- **Generate a TypeScript client** (optional) from the schema with tools like `openapi-typescript` or `swagger-typescript-api` — frontend then types every endpoint automatically.
- Bump `VERSION` in `SPECTACULAR_SETTINGS` whenever you release breaking API changes.

---

## Quick checklist

- [ ] `pip install drf-spectacular`
- [ ] `"drf_spectacular"` in `INSTALLED_APPS`
- [ ] `DEFAULT_SCHEMA_CLASS` set in `REST_FRAMEWORK`
- [ ] `SPECTACULAR_SETTINGS` (title, version, JWT security, tags)
- [ ] Routes: `api/schema/`, `api/docs/`, `api/redoc/`
- [ ] Server runs; `/api/docs/` shows endpoints
- [ ] Optional: `@extend_schema` on custom `APIView`s
- [ ] Optional: CLI export `manage.py spectacular --file schema.yaml`

You now have the same Swagger setup as this project — reusable on any Django + DRF codebase.
