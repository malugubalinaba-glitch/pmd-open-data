from django.conf import settings
from django.db import models
from django.utils import timezone

class Role(models.TextChoices):
    RESEARCHER = "researcher", "Researcher"
    CONTRIBUTOR = "contributor", "Contributor"
    REVIEWER = "reviewer", "Reviewer"

class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.RESEARCHER)
    phone_number = models.CharField(max_length=32, blank=True)
    phone_country_code = models.CharField(max_length=8, default="+255")
    nationality = models.CharField(max_length=100, blank=True)
    email_notifications = models.BooleanField(default=True)
    product_notifications = models.BooleanField(default=True)

class EmailChangeRequest(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_change_requests")
    email = models.EmailField()
    token = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    message = models.TextField()
    kind = models.CharField(max_length=40, default="account")
    link = models.CharField(max_length=240, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at", "-id"]

class DatasetHistory(models.Model):
    class Action(models.TextChoices):
        VIEWED = "viewed", "Viewed"
        DOWNLOADED = "downloaded", "Downloaded"
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="dataset_history")
    dataset = models.ForeignKey("Dataset", on_delete=models.CASCADE, related_name="history_entries")
    version = models.ForeignKey("DatasetVersion", null=True, blank=True, on_delete=models.SET_NULL, related_name="history_entries")
    action = models.CharField(max_length=20, choices=Action.choices)
    occurred_at = models.DateTimeField(default=timezone.now)
    class Meta:
        ordering = ["-occurred_at", "-id"]
        indexes = [models.Index(fields=["user", "occurred_at"])]

class Topic(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    def __str__(self): return self.name

class Region(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    def __str__(self): return self.name

class Dataset(models.Model):
    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=240)
    description = models.TextField()
    topic = models.ForeignKey(Topic, on_delete=models.PROTECT, related_name="datasets")
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="datasets")
    publisher = models.CharField(max_length=200)
    original_source = models.URLField(blank=True)
    license_terms = models.TextField(blank=True)
    collection_method = models.TextField(blank=True)
    coverage_start = models.DateField(null=True, blank=True)
    coverage_end = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="datasets_created")
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.title

class VersionStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING = "pending", "Pending review"
    PUBLISHED = "published", "Published"
    CHANGES = "changes_requested", "Changes requested"

class DatasetVersion(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="versions")
    version = models.PositiveIntegerField()
    status = models.CharField(max_length=30, choices=VersionStatus.choices, default=VersionStatus.DRAFT)
    publication_date = models.DateField(null=True, blank=True)
    csv_file = models.FileField(upload_to="datasets/%Y/%m/", blank=True)
    external_url = models.URLField(blank=True)
    row_count = models.PositiveIntegerField(default=0)
    preview_rows = models.JSONField(default=list, blank=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="versions_submitted")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="versions_reviewed")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["dataset", "version"], name="unique_dataset_version")]
        ordering = ["-version"]

class ColumnDefinition(models.Model):
    version = models.ForeignKey(DatasetVersion, on_delete=models.CASCADE, related_name="columns")
    position = models.PositiveIntegerField(default=0)
    name = models.CharField(max_length=120)
    data_type = models.CharField(max_length=50, default="text")
    unit = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    class Meta: ordering = ["position", "id"]

class SavedDataset(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_datasets")
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: constraints = [models.UniqueConstraint(fields=["user", "dataset"], name="unique_saved_dataset")]

class DownloadEvent(models.Model):
    version = models.ForeignKey(DatasetVersion, on_delete=models.CASCADE, related_name="download_events")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    occurred_at = models.DateTimeField(default=timezone.now)
    successful = models.BooleanField(default=True)
    class Meta: indexes = [models.Index(fields=["occurred_at", "version"])]

