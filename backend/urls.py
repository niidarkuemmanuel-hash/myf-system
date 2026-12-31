from django.conf import settings
from accounts.media import uploaded_file
from accounts.public import landing, publish
from django.contrib import admin
from django.urls import include, path
from django.http import FileResponse
from django.views.decorators.http import require_safe



@require_safe
def homepage(request):
    return FileResponse((settings.BASE_DIR / "index.html").open("rb"), content_type="text/html; charset=utf-8")


@require_safe
def logo(request):
    return FileResponse((settings.BASE_DIR / "logo.jpg").open("rb"), content_type="image/jpeg")


urlpatterns = [
    path("media/<path:name>", uploaded_file),
    path("", landing),
    path("portal/", homepage),
    path("api/public-entries/", publish),
    path("api/public-entries/<int:pk>/", publish),
    path("index.html", homepage),
    path("logo.jpg", logo),
    path("portal/logo.jpg", logo),
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
]

