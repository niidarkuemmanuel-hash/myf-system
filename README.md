# MYF System

Django serves the membership interface and API together. Use Python 3.12 for the tested setup.

## Local setup on macOS or Linux

Run these commands from the repository root using a fresh local database.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ for the member interface. Django admin is at /admin/. A new superuser gets an approved treasurer profile automatically. Use a separate ordinary account to test sign-up and approval.

Use Django for local previews. A separate static web server now needs to proxy /api/ and /media/ to Django. Opening index.html directly still uses the local API on port 8000.

## Checks

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

## Before deployment

The existing settings are for local development. Keep member records and uploaded media private. Replace the development secret with an environment-provided value, turn off debug mode, restrict hosts and cross-origin access, configure HTTPS and secure cookies, and review the results of `python manage.py check --deploy`. Back up any existing database before applying migrations.
