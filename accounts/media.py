"""Serve published and member-only uploads through separate access checks."""
import mimetypes

from django.core.files.storage import default_storage
from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe
from rest_framework.authtoken.models import Token

from .models import AboutPhoto, Announcement, Leader, PublicEntry, SiteSettings


@require_safe
def uploaded_file(request, name):
    if any(part in ("", ".", "..") for part in name.split("/")) or "\\" in name:
        raise Http404
    media_type = mimetypes.guess_type(name)[0] or ""
    if not media_type.startswith(("image/", "audio/", "video/")) or media_type == "image/svg+xml":
        raise Http404
    public = (PublicEntry.objects.filter(picture=name).exists()
              or SiteSettings.objects.filter(login_background=name).exists())
    if not public:
        key = request.session.get("media_access")
        if not key or not Token.objects.filter(
            key=key, user__is_active=True, user__profile__status="approved"
        ).exists():
            raise Http404
        if not (AboutPhoto.objects.filter(image=name).exists()
                or Leader.objects.filter(photo=name).exists()
                or SiteSettings.objects.filter(anthem_audio=name).exists()
                or Announcement.objects.filter(media=name).exists()):
            raise Http404
    try:
        response = FileResponse(default_storage.open(name), content_type=media_type)
    except FileNotFoundError:
        raise Http404
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
