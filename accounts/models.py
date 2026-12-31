from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    ROLES = [
        ("member", "Member"),
        ("chairman", "Chairman"),
        ("secretary", "Secretary"),
        ("executive", "Executive"),
        ("treasurer", "Treasurer"),
    ]
    STATUSES = [
        ("pending", "Pending approval"),
        ("approved", "Approved"),
        ("removed", "Removed"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    level = models.CharField(max_length=100, blank=True)
    school = models.CharField(max_length=150, blank=True)
    group = models.ForeignKey(
        "Group", on_delete=models.SET_NULL, null=True, blank=True, related_name="members"
    )
    role = models.CharField(max_length=20, choices=ROLES, default="member")
    status = models.CharField(max_length=20, choices=STATUSES, default="pending")

    def __str__(self):
        return f"{self.full_name or self.user.username} ({self.role}, {self.status})"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        if instance.is_superuser:
            Profile.objects.create(
                user=instance,
                full_name=instance.username,
                role="treasurer",
                status="approved",
            )
        else:
            Profile.objects.create(user=instance, full_name=instance.username)


class Group(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "fellowship group"
        verbose_name_plural = "fellowship groups"

    def __str__(self):
        return self.name


class Announcement(models.Model):
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    media = models.FileField(upload_to="announcements/", blank=True, null=True)
    media_type = models.CharField(max_length=10, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class AttendanceRecord(models.Model):
    event = models.CharField(max_length=200)
    date = models.DateField()
    present = models.ManyToManyField(Profile, blank=True, related_name="attended")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.event} ({self.date})"


class SiteSettings(models.Model):
    login_background = models.FileField(upload_to="site/", blank=True, null=True)
    short_name = models.CharField(max_length=60, default="Rev. Ebmmc MYF")
    motto = models.TextField(default="We work.\nWe witness.\nWe worship.")
    intro_text = models.TextField(
        default="Rev. Ebmmc MYF. Log in to see notices, your attendance and who is in the fellowship."
    )
    about_text = models.TextField(blank=True)
    meeting_info = models.TextField(blank=True)
    contact_info = models.TextField(blank=True)
    vision_text = models.TextField(blank=True)
    mission_text = models.TextField(blank=True)
    uniform_text = models.TextField(blank=True)
    anthem_title = models.CharField(max_length=120, blank=True)
    anthem_text = models.TextField(blank=True)
    anthem_audio = models.FileField(upload_to="site/", blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Site settings"


class RegistrationForm(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    questions = models.JSONField(default=list, blank=True)
    is_open = models.BooleanField(default=True)
    closes_on = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="forms_created",
    )
    editors = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="forms_shared"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class FormResponse(models.Model):
    form = models.ForeignKey(
        RegistrationForm, on_delete=models.CASCADE, related_name="responses"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="form_responses"
    )
    answers = models.JSONField(default=dict, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["submitted_at"]
        unique_together = ("form", "user")

    def __str__(self):
        return f"{self.user} - {self.form}"


from django.utils import timezone


class DuesItem(models.Model):
    name = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField(null=True, blank=True)
    members = models.ManyToManyField(Profile, blank=True, related_name="dues_items")
    monthly = models.BooleanField(default=False)
    start_month = models.DateField(null=True, blank=True)
    end_month = models.DateField(null=True, blank=True)
    member_starts = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class DuesPayment(models.Model):
    METHODS = [
        ("cash", "Cash"),
        ("momo", "Mobile money"),
        ("bank", "Bank transfer"),
        ("other", "Other"),
        ("waived", "Waived"),
    ]

    item = models.ForeignKey(DuesItem, on_delete=models.CASCADE, related_name="payments")
    member = models.ForeignKey(
        Profile, on_delete=models.CASCADE, related_name="dues_payments"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHODS, default="cash")
    paid_on = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["paid_on", "id"]

    def __str__(self):
        return f"{self.member} - {self.item} - {self.amount}"


class AboutPhoto(models.Model):
    SECTIONS = [
        ("story", "Our story"),
        ("uniform", "Our uniform"),
        ("moments", "Moments"),
    ]

    section = models.CharField(max_length=20, choices=SECTIONS)
    image = models.FileField(upload_to="about/")
    caption = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.section}: {self.caption or self.image.name}"


class Leader(models.Model):
    name = models.CharField(max_length=150)
    position = models.CharField(max_length=80)
    photo = models.FileField(upload_to="leaders/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} ({self.position})"


class PublicEntry(models.Model):
    TYPES = [
        ("welcome", "Chairman's welcome"), ("history", "History"),
        ("mission", "Mission"), ("vision", "Vision"), ("anthem", "Anthem"),
        ("leader", "Executive"), ("event", "Programme"), ("gallery", "Gallery"),
        ("visit", "Meeting information"),
    ]
    kind = models.CharField(max_length=12, choices=TYPES)
    title = models.CharField(max_length=120)
    body = models.TextField(blank=True, max_length=4000)
    date = models.DateField(null=True, blank=True)
    picture = models.ImageField(upload_to="public/", blank=True)

    class Meta:
        ordering = ["-id"]


class Birthday(models.Model):
    profile = models.OneToOneField(Profile, on_delete=models.CASCADE)
    month = models.PositiveSmallIntegerField()
    day = models.PositiveSmallIntegerField()
    shared = models.BooleanField(default=False)
