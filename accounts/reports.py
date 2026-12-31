from collections import Counter
from datetime import date
from decimal import Decimal
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .dues_views import is_treasurer, item_data
from .models import AttendanceRecord, DuesItem, DuesPayment, Profile
from .views import is_staff_member


def period(query, field, start, end):
    if start:
        query = query.filter(**{field + "__gte": start})
    if end:
        query = query.filter(**{field + "__lte": end})
    return query


def attendance(start, end):
    sessions = period(AttendanceRecord.objects.all(), "date", start, end)
    counts = Counter()
    meetings = []
    register = []
    for meeting in sessions.prefetch_related("present").order_by("-date", "-id"):
        people = list(meeting.present.all())
        meetings.append([meeting.date, meeting.event, len(people)])
        for person in people:
            counts[person.pk] += 1
            register.append([meeting.date, meeting.event, person.pk, person.full_name])
    n = len(meetings)
    members = [
        [p.pk, p.full_name, counts[p.pk], n, round(100 * counts[p.pk] / n, 1) if n else None]
        for p in Profile.objects.filter(status="approved").order_by("full_name", "pk")
    ]
    return {
        "Meetings": [["Date", "Meeting", "Present"], *meetings],
        "Current members": [["Member ID", "Name", "Attended", "Meetings", "Attendance (%)"], *members],
        "Register": [["Date", "Meeting", "Member ID", "Name"], *register],
    }


def finance(start, end):
    payments = period(DuesPayment.objects.all(), "paid_on", start, end)
    ledger = [["Date", "Item", "Member ID", "Member", "Method", "Received", "Waived"]]
    totals = Counter()
    for p in payments.select_related("item", "member").order_by("-paid_on", "-id"):
        waived = p.method == "waived"
        totals[p.method] += p.amount
        ledger.append([p.paid_on, p.item.name, p.member_id, p.member.full_name,
                       p.get_method_display(), 0 if waived else p.amount, p.amount if waived else 0])
    summary = [["Payment method", "Received", "Waived"]]
    for method, label in DuesPayment.METHODS:
        amount = totals[method]
        summary.append([label, 0 if method == "waived" else amount, amount if method == "waived" else 0])
    summary.append(["Total", sum(totals.values()) - totals["waived"], totals["waived"]])
    balances = [["Item", "Members", "Charged", "Paid", "Waived", "Outstanding"]]
    for item in DuesItem.objects.all():
        row = item_data(item)
        balances.append([item.name, row["people"], *[
            Decimal(row[k]) for k in ("expected", "collected", "waived", "outstanding")
        ]])
    return {"Period totals": summary, "Transactions": ledger, "Current balances": balances}


def workbook(tables, kind, start, end):
    book = Workbook()
    book.remove(book.active)
    for name, rows in tables.items():
        sheet = book.create_sheet(name)
        sheet.freeze_panes = "A3"
        sheet.sheet_view.showGridLines = False
        scope = f"{start or 'Beginning'} to {end or 'latest'}"
        if name == "Current balances":
            scope = "All dates · Current assignments excluding removed members"
        title = sheet.cell(1, 1, name + "  |  " + scope + ("  |  GHS" if kind == "finance" else ""))
        sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(rows[0]))
        title.font = Font(bold=True, color="FFFFFF", size=13)
        title.fill = PatternFill("solid", fgColor="1C214E")
        sheet.row_dimensions[1].height = 28
        for i, row in enumerate(rows, 2):
            for j, value in enumerate(row, 1):
                cell = sheet.cell(i, j)
                if isinstance(value, str):
                    cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)
                    cell.data_type = "s"
                else:
                    cell.value = value
                if i == 2:
                    cell.font = Font(bold=True, color="171941")
                    cell.fill = PatternFill("solid", fgColor="FFD45D")
                    sheet.column_dimensions[cell.column_letter].width = 32 if j <= 2 or value == "Member" else 19
                elif isinstance(value, Decimal):
                    cell.number_format = '#,##0.00'
                elif isinstance(value, date):
                    cell.number_format = "dd mmm yyyy"
        if name != "Period totals":
            sheet.auto_filter.ref = f"A2:{get_column_letter(len(rows[0]))}{len(rows)+1}"
    stream = BytesIO()
    book.save(stream)
    response = HttpResponse(stream.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="MYF-{kind}.xlsx"'
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def report(request, kind):
    if not is_staff_member(request.user) or (kind == "finance" and not is_treasurer(request.user)):
        return Response({"error": "This report is restricted."}, status=403)
    if kind not in ("finance", "attendance"):
        return Response(status=404)
    try:
        start, end = [date.fromisoformat(v) if v else None for v in
                      (request.GET.get("start"), request.GET.get("end"))]
        if start and end and start > end:
            raise ValueError
    except ValueError:
        return Response({"error": "Choose a valid date range."}, status=400)
    tables = (finance if kind == "finance" else attendance)(start, end)
    if request.GET.get("download") == "xlsx":
        result = workbook(tables, kind, start, end)
    else:
        tables.pop("Register", None)
        tables.pop("Transactions", None)
        result = Response(tables)
    result["Cache-Control"] = "private, no-store"
    return result
