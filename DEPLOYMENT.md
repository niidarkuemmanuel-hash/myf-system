# MYF deployment checklist

Use a Python 3.12 web service with PostgreSQL and a private persistent filesystem for uploads.
Keep the existing SQLite database and uploads backed up. A fresh migration builds tables only.
If there are existing records, rehearse the data transfer and reconcile attendance, balances,
member counts and uploaded files before moving traffic. Do not include local databases or uploads in Git.

## Host settings

Set these through the hosting service's secret manager.

- DJANGO_SETTINGS_MODULE=backend.production
- DJANGO_SECRET_KEY generated separately for production, at least 50 random characters
- DJANGO_ALLOWED_HOSTS as a comma-separated list of exact DNS names
- PGDATABASE, PGHOST, PGPORT, PGUSER and PGPASSWORD for the application's PostgreSQL account
- PGSSLROOTCERT pointing to the trusted CA file for the database. Use a DNS name matching the server certificate.
- MYF_MEDIA_ROOT as an existing, writable, persistent directory outside staticfiles. Never serve this directory directly.
- TRUST_HTTPS_PROXY=1 only if the trusted proxy removes client-supplied X-Forwarded-Proto and sets its own value.

Install requirements and collect static files with the production settings. If the disk is mounted only at runtime,
use a separate temporary media directory during the build. Keep it distinct from the runtime mount.

    pip install -r requirements.txt
    python manage.py collectstatic --noinput
    python manage.py check --deploy
    python manage.py migrate --noinput
    gunicorn backend.wsgi:application --bind 0.0.0.0:$PORT

Run migrations once per release after backing up. For an empty installation, run
python manage.py createsuperuser in the private host console. The first superuser receives the treasurer role.
Review HSTS for subdomains and preloading only after the domain and HTTPS coverage are confirmed.

## Before inviting members

- Validate database certificate verification, automatic backups and restoration of both database and uploads.
- Verify HTTPS redirects, host filtering, login, registration, approvals, report permissions and file access.
- Keep /media/ and /api/ out of shared caches. Restrict login attempts at the proxy and monitor errors.
- Have existing users sign in again to establish their media session. Logging out revokes the shared account token across devices.
- The visitor page is at / and the member application is at /portal/. Use the same HTTPS origin.
- Confirm public content and image permissions with the fellowship. Remove any sample records before launch.
