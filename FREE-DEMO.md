# Free trial site for MYF demonstrations

Use fictional records only. The demo has its own SQLite file, key and uploads under ~/.myf-demo.
The site is public once activated. Use local previews instead if showing it privately.

1. Extract the source into ~/myf-system on PythonAnywhere. Use the review branch containing this guide.
2. In a Bash console run the following, substituting the hostname shown in Web.

       cd ~/myf-system
       python3.12 -m venv ~/.virtualenvs/myf
       source ~/.virtualenvs/myf/bin/activate
       pip install --no-cache-dir -r requirements-demo.txt
       python setup_demo.py YOURNAME.pythonanywhere.com
       python manage.py createsuperuser --settings=backend.demo

3. Choose Manual configuration and Python 3.12 for one free web app. Set its virtualenv path to /home/YOURNAME/.virtualenvs/myf. Replace its WSGI configuration with the following, changing YOURNAME.

       import os, sys
       sys.path.insert(0, "/home/YOURNAME/myf-system")
       os.environ["DJANGO_SETTINGS_MODULE"] = "backend.demo"
       from django.core.wsgi import get_wsgi_application
       application = get_wsgi_application()

4. Reload and check / and /portal/ over HTTPS. Do not expose the uploads directory through static file mappings.
5. Check the Web tab for expiry and renew before the deadline. Watch disk usage. No database or user photos are bundled.
