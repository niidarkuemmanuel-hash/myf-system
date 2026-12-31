from datetime import date
from io import BytesIO

from django.contrib.auth.models import User
from django.test import TestCase
from openpyxl import load_workbook
from rest_framework.test import APIClient

from .models import AttendanceRecord, DuesItem, DuesPayment


class ReportTests(TestCase):
    attendance = "/api/reports/attendance/"
    finance = "/api/reports/finance/"

    def setUp(self):
        self.api = APIClient()
        self.users = {}
        for role in ("member", "executive", "chairman", "secretary", "treasurer"):
            user = User.objects.create_user(role)
            user.profile.role = role
            user.profile.status = "approved"
            user.profile.full_name = role.title()
            user.profile.save()
            self.users[role] = user
        self.member = self.users["member"].profile

    def test_permissions(self):
        self.assertIn(self.api.get(self.attendance).status_code, [401, 403])
        for role, user in self.users.items():
            self.api.force_authenticate(user)
            for suffix in ("", "?download=xlsx"):
                with self.subTest(role=role, suffix=suffix):
                    self.assertEqual(self.api.get(self.finance + suffix).status_code,
                                     200 if role == "treasurer" else 403)
                    self.assertEqual(self.api.get(self.attendance + suffix).status_code,
                                     200 if role in ("chairman", "secretary", "treasurer") else 403)
        user = self.users["treasurer"]
        user.profile.status = "removed"
        user.profile.save()
        self.api.force_authenticate(user)
        self.assertEqual(self.api.get(self.finance).status_code, 403)

    def test_attendance_limits_and_excel(self):
        self.api.force_authenticate(self.users["secretary"])
        for day in (1, 2, 3):
            meeting = AttendanceRecord.objects.create(event="=1+1", date=date(2026, 11, day))
            if day != 2:
                meeting.present.add(self.member)
        period = {"start": "2026-11-02", "end": "2026-11-03"}
        data = self.api.get(self.attendance, period).data
        self.assertEqual(len(data["Meetings"]), 3)
        self.assertIn([self.member.id, "Member", 1, 2, 50], data["Current members"])
        result = self.api.get(self.attendance, dict(period, download="xlsx"))
        book = load_workbook(BytesIO(result.content))
        self.assertEqual(book["Meetings"]["B3"].data_type, "s")
        self.assertEqual(book["Register"].max_row, 3)
        self.assertEqual(self.api.get(self.attendance, {"start": "invalid"}).status_code, 400)
        self.assertEqual(self.api.get(self.attendance, {"start": "2026-11-04", "end": "2026-11-01"}).status_code, 400)

    def test_filtered_receipts_and_all_time_balance(self):
        self.api.force_authenticate(self.users["treasurer"])
        item = DuesItem.objects.create(name="Annual", amount="100.00")
        item.members.add(self.member)
        for day, method, amount in [(1, "cash", "20"), (2, "momo", "35.25"), (2, "waived", "10")]:
            DuesPayment.objects.create(item=item, member=self.member, method=method,
                                       amount=amount, paid_on=date(2026, 11, day))
        period = {"start": "2026-11-02"}
        data = self.api.get(self.finance, period).data
        self.assertEqual(data["Period totals"][-1], ["Total", 35.25, 10])
        self.assertEqual(data["Current balances"][1][-1], 34.75)
        result = self.api.get(self.finance, dict(period, download="xlsx"))
        book = load_workbook(BytesIO(result.content))
        self.assertEqual(book["Transactions"].max_row, 4)
        self.assertEqual(book["Current balances"]["F3"].value, 34.75)
        self.assertEqual(book["Period totals"]["B8"].value, 35.25)
