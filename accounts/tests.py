from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient


class HomepageTests(TestCase):
    def test_homepage_and_logo(self):
        for url in ("/", "/index.html"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'"/api"', b"".join(response.streaming_content))
        response = self.client.get("/logo.jpg")
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertTrue(b"".join(response.streaming_content))

    def test_private_files_are_not_served(self):
        for path in ("/backend/settings.py", "/db.sqlite3"):
            self.assertEqual(self.client.get(path).status_code, 404)


class MembershipTests(TestCase):
    def setUp(self):
        self.staff = APIClient()
        self.staff.force_authenticate(User.objects.create_superuser(username="test-admin"))
        self.member = APIClient()
        self.credentials = {"username": "test-member", "password": "test-only-123"}
        signup = self.member.post("/api/signup/", {
            **self.credentials, "full_name": "Test Member", "phone": "0000000000",
        })
        self.assertEqual(signup.status_code, 201)
        self.profile = User.objects.get(username="test-member").profile
        self.approve = f"/api/approve/{self.profile.pk}/"

    def test_approval_and_removal(self):
        login = "/api/login/"
        self.assertEqual(self.member.post(login, self.credentials).status_code, 403)
        self.assertEqual(self.staff.post(self.approve).status_code, 200)
        response = self.member.post(login, self.credentials)
        self.assertEqual(response.status_code, 200)
        self.member.credentials(HTTP_AUTHORIZATION="Token " + response.data["token"])
        self.assertEqual(self.member.get("/api/me/").status_code, 200)
        self.assertEqual(self.member.post(self.approve).status_code, 403)
        removed = self.staff.post(f"/api/members/{self.profile.pk}/remove/")
        self.assertEqual(removed.status_code, 200)
        self.assertEqual(self.member.get("/api/me/").status_code, 401)
        self.assertEqual(self.staff.post(self.approve).status_code, 409)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.status, "removed")

    def test_inactive_signup_cannot_be_approved(self):
        self.profile.user.is_active = False
        self.profile.user.save()
        self.assertEqual(self.staff.post(self.approve).status_code, 409)
