import uuid

from django import forms
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_safe
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import PublicEntry
from .views import is_staff_member


@require_safe
def landing(request):
    sections = {kind: [] for kind, _ in PublicEntry.TYPES}
    today = timezone.localdate()
    for entry in PublicEntry.objects.all():
        if entry.kind == "event" and (not entry.date or entry.date < today):
            continue
        sections[entry.kind].append(entry)
    sections["event"].sort(key=lambda event: event.date)
    return render(request, "fellowship.html", sections)


class EntryForm(forms.ModelForm):
    class Meta:
        model = PublicEntry
        fields = ["kind", "title", "body", "date", "picture"]

    def clean(self):
        data = super().clean()
        if data.get("kind") == "event" and not data.get("date"):
            self.add_error("date", "Choose a programme date.")
        if data.get("kind") == "gallery" and not (data.get("picture") or self.instance.picture):
            self.add_error("picture", "Choose a photo.")
        return data

    def clean_picture(self):
        picture = self.cleaned_data.get("picture")
        if "picture" in self.files and picture:
            ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(picture.content_type)
            if not ext or picture.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Use a JPEG, PNG or WebP up to 5 MB.")
            picture.name = f"{uuid.uuid4().hex}.{ext}"
        return picture


@api_view(["GET", "POST", "DELETE"])
@permission_classes([IsAuthenticated])
def publish(request, pk=None):
    if not is_staff_member(request.user):
        return Response({"error": "Executive access required."}, status=403)
    if request.method == "GET":
        return Response(list(PublicEntry.objects.values("id", "kind", "title", "body", "date")))
    entry = get_object_or_404(PublicEntry, pk=pk) if pk else None
    old = entry.picture if entry else None
    if request.method == "DELETE":
        if not entry:
            return Response(status=405)
        entry.delete()
        if old:
            old.delete(save=False)
        return Response(status=204)
    if request.data.get("confirm") != "yes":
        return Response({"error": "Confirm that the content is cleared for public display."}, status=400)
    form = EntryForm(request.POST, request.FILES, instance=entry)
    if not form.is_valid():
        return Response(form.errors, status=400)
    saved = form.save()
    if old and old.name != saved.picture.name:
        old.delete(save=False)
    return Response({"id": saved.pk})
