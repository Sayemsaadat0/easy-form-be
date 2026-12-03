# Setting Up a Django Project from Scratch

This guide walks you through creating and running a new Django project from an empty directory.

**Commands are provided for both macOS/Linux and Windows (PowerShell).**

---

## Prerequisites

- **Python 3.10+** installed
  - macOS/Linux: `python3 --version`
  - Windows: `python --version`

---

## Step 1: Create the project directory


```bash
mkdir easy-form-be
cd easy-form-be
```


---

## Step 2: Create a virtual environment

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> **Windows note:** If activation is blocked, run PowerShell as Administrator or run:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

**Verify activation** — your terminal prompt should show `(.venv)`.

---

## Step 3: Install Django

With the virtual environment activated:

```bash
pip install django
```

Verify the installation:

```bash
django-admin --version
```

---

## Step 4: Create the Django project

```bash
django-admin startproject config .
```

- `config` is the project package name (change it if you like).
- The `.` places the project files in the **current directory** instead of creating a nested folder.

**Resulting structure:**

```
easy-form-be/
├── .venv/
├── manage.py
└── config/
    ├── __init__.py
    ├── asgi.py
    ├── settings.py
    ├── urls.py
    └── wsgi.py
```

---

## Step 5: Run database migrations

```bash
python manage.py migrate
```

---


## Step 6: Start the development server

```bash
python manage.py runserver
```

Open your browser and visit:

- **App:** <http://127.0.0.1:8000/>
- **Admin panel:** <http://127.0.0.1:8000/admin/>

Press `Ctrl + C` in the terminal to stop the server.

---

## Step 7: Create an app (optional)

```bash
python manage.py startapp myapp
```

Register `myapp` in `config/settings.py`:

```python
INSTALLED_APPS = [
    # ...
    'myapp',
]
```

Then apply migrations again if the app has models:

```bash
python manage.py makemigrations
python manage.py migrate
```

---

## Troubleshooting

| Issue | Solution |
|---|---|
| `python` not found (macOS/Linux) | Use `python3` instead of `python` |
| PowerShell activation blocked | Run: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `django-admin` not found | Ensure the virtual environment is activated, then reinstall: `pip install django` |
| Port 8000 already in use | Run on another port: `python manage.py runserver 8001` |
