from datetime import date, timedelta

from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Birthday
from .views import is_approved


@api_view(["GET", "POST", "DELETE"])
@permission_classes([IsAuthenticated])
def birthdays(request):
    if not is_approved(request.user):
        return Response({"error": "Approval required."}, status=403)
    profile = request.user.profile
    mine = Birthday.objects.filter(profile=profile)
    if request.method == "DELETE":
        mine.delete()
    elif request.method == "POST":
        try:
            day, month = request.data.get("day"), request.data.get("month")
            shared = request.data.get("shared", False)
            if type(day) is not int or type(month) is not int or type(shared) is not bool:
                raise ValueError
            date(2000, month, day)
        except (ValueError, OverflowError):
            return Response({"error": "Enter a valid birthday."}, status=400)
        Birthday.objects.update_or_create(
            profile=profile, defaults={"month": month, "day": day, "shared": shared}
        )
    today = timezone.localdate()
    upcoming = []
    people = Birthday.objects.filter(
        shared=True, profile__status="approved", profile__user__is_active=True
    ).exclude(profile=profile).select_related("profile")
    dates = [today + timedelta(days=i) for i in range(8)]
    for person in people:
        for when in dates:
            if (person.month, person.day) == (when.month, when.day):
                upcoming.append({"name": person.profile.full_name, "date": when})
                break
    return Response({
        "mine": mine.values("day", "month", "shared").first(),
        "today": today,
        "upcoming": sorted(upcoming, key=lambda row: (row["date"], row["name"])),
    })
