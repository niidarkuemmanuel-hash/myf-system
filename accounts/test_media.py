from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from .models import AboutPhoto, PublicEntry


class MediaTests(TestCase):
    def test_media_access_and_logout(self):
        with TemporaryDirectory() as tmp, self.settings(MEDIA_ROOT=tmp):
            private = AboutPhoto.objects.create(
                section="story", image=SimpleUploadedFile("test.jpg", b"example")
            ).image.url
            public = PublicEntry.objects.create(
                kind="gallery", title="Test", picture=SimpleUploadedFile("test.jpg", b"other")
            ).picture.url
            client = APIClient()
            self.assertEqual(client.get(private).status_code, 404)
            self.assertEqual(client.get(public).status_code, 200)
            credentials = {"username": "demo", "password": "test-only-password"}
            user = User.objects.create_user(**credentials)
            user.profile.status = "approved"
            user.profile.save()
            key = client.post("/api/login/", credentials).data["token"]
            self.assertEqual(client.get(private).status_code, 200)
            self.assertEqual(client.get("/media/about/missing.jpg").status_code, 404)
            client.credentials(HTTP_AUTHORIZATION="Token " + key)
            self.assertEqual(client.post("/api/logout/").status_code, 204)
            self.assertEqual(client.get(private).status_code, 404)
            self.assertEqual(client.get("/api/me/").status_code, 401)
