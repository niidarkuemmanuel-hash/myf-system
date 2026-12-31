"""Run once inside a dedicated PythonAnywhere virtual environment."""
import os
import re
import secrets
import sys
from pathlib import Path

if __name__ == "__main__":
    if len(sys.argv) != 2 or not re.fullmatch(r"[a-zA-Z0-9-]+(?:[.]eu)?[.]pythonanywhere[.]com", sys.argv[1]):
        sys.exit("Usage: python setup_demo.py YOURNAME.pythonanywhere.com")
    root = Path(os.environ.get("MYF_DEMO_DIR", Path.home() / ".myf-demo"))
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = root / "secret"
    if not key.exists():
        with key.open("x") as f:
            f.write(secrets.token_urlsafe(60))
    (root / "host").write_text(sys.argv[1].lower())
    (root / "uploads").mkdir(exist_ok=True)
    os.environ["DJANGO_SETTINGS_MODULE"] = "backend.demo"
    import django
    django.setup()
    from django.core.management import call_command
    call_command("migrate", interactive=False)
    call_command("collectstatic", interactive=False, verbosity=0)
    call_command("check")
    print("Demo ready. Use only fictitious records.")
