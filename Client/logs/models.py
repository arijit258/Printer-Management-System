from django.db import models

from django.db import models
from django.utils import timezone


class PrintServer(models.Model):
    name = models.CharField(max_length=100)      # "Main Print Server", "CPP Server", etc.
    host = models.CharField(max_length=100, unique=True)  # IP or hostname, e.g. "10.1.1.139"
    enabled = models.BooleanField(default=True)
    description = models.TextField(null=True, blank=True)
    plant = models.CharField(max_length=100, null=True, blank=True)  # optional, e.g. "CPP", "NCU"

    def __str__(self):
        return f"{self.name} ({self.host})"

class PrintJob(models.Model):
    server = models.ForeignKey(
        PrintServer,
        on_delete=models.CASCADE,
        null=True,          # keep null for now, we’ll backfill
        blank=True,
        related_name="jobs",
    )
    remote_host = models.CharField(max_length=50)
    event_id = models.IntegerField()
    time_created = models.DateTimeField()
    job_id = models.CharField(max_length=100, null=True, blank=True)
    printer = models.CharField(max_length=255, null=True, blank=True)
    document = models.CharField(max_length=1024, null=True, blank=True)
    user = models.CharField(max_length=255, null=True, blank=True)
    client = models.CharField(max_length=255, null=True, blank=True)
    port_or_queue = models.CharField(max_length=255, null=True, blank=True)
    size_bytes = models.BigIntegerField(default=0)
    pages = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["printer"]),
            models.Index(fields=["time_created"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["server", "time_created", "job_id", "printer"],
                name="unique_printjob_event",
            )
        ]
    def __str__(self):
        return f"{self.time_created} - {self.user} - {self.document}"


from django.db import models
from django.utils import timezone


class ImportStatus(models.Model):
    name = models.CharField(max_length=50, unique=True)
    last_run = models.DateTimeField(null=True, blank=True)
    last_success = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(null=True, blank=True)
    total_runs = models.IntegerField(default=0)
    total_success = models.IntegerField(default=0)

    def __str__(self):
        return f"ImportStatus({self.name})"

    @classmethod
    def touch_run(cls, name="print_import"):
        obj, _ = cls.objects.get_or_create(name=name)
        obj.last_run = timezone.now()
        obj.total_runs += 1
        obj.save()
        return obj

    @classmethod
    def touch_success(cls, name="print_import"):
        obj, _ = cls.objects.get_or_create(name=name)
        obj.last_success = timezone.now()
        obj.last_error = None
        obj.total_success += 1
        obj.save()
        return obj

    @classmethod
    def touch_error(cls, error_msg, name="print_import"):
        obj, _ = cls.objects.get_or_create(name=name)
        obj.last_error = str(error_msg)[:2000]
        obj.save()
        return obj

class ADUser(models.Model):
    name = models.CharField(max_length=255)
    user = models.CharField(max_length=255, unique=True)  # AD ID / username

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"   # IMPORTANT: table name as per your requirement
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.user})"




# class PrintIncidentEvent(models.Model):
#     server = models.ForeignKey(PrintServer, on_delete=models.CASCADE, related_name="incidents")
#     event_id = models.IntegerField(db_index=True)
#     record_id = models.BigIntegerField(db_index=True)
#     level = models.IntegerField(null=True, blank=True)
#     task = models.IntegerField(null=True, blank=True)
#     opcode = models.IntegerField(null=True, blank=True)
#     provider = models.CharField(max_length=255, null=True, blank=True)

#     time_created = models.DateTimeField(null=True, blank=True, db_index=True)

#     job_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
#     printer = models.CharField(max_length=255, null=True, blank=True, db_index=True)
#     driver = models.CharField(max_length=255, null=True, blank=True, db_index=True)

#     raw = models.JSONField(default=dict)

#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         unique_together = ("server", "record_id")
#         indexes = [
#             models.Index(fields=["printer", "event_id", "time_created"]),
#             models.Index(fields=["job_id", "time_created"]),
#         ]


# class IncidentRCASummary(models.Model):
#     server = models.ForeignKey(PrintServer, on_delete=models.CASCADE, related_name="rcas")

#     scope = models.CharField(max_length=20, choices=[("printer", "printer"), ("job", "job")], db_index=True)
#     printer = models.CharField(max_length=255, null=True, blank=True, db_index=True)
#     job_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
#     driver = models.CharField(max_length=255, null=True, blank=True)

#     incident_type = models.CharField(max_length=255)
#     root_cause = models.TextField()
#     confidence = models.FloatField()

#     evidence = models.JSONField(default=list)
#     recommended_actions = models.JSONField(default=list)

#     window_start = models.DateTimeField(null=True, blank=True)
#     window_end = models.DateTimeField(null=True, blank=True)

#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         indexes = [
#             models.Index(fields=["server", "printer", "created_at"]),
#             models.Index(fields=["server", "scope", "confidence"]),
#         ]


# models.py  (add/replace these incident models)

from django.db import models
from django.utils import timezone

class PrintIncidentEvent(models.Model):
    server = models.ForeignKey("PrintServer", on_delete=models.CASCADE, related_name="incidents")
    event_id = models.IntegerField(db_index=True)
    record_id = models.BigIntegerField(db_index=True)

    level = models.IntegerField(null=True, blank=True)
    task = models.IntegerField(null=True, blank=True)
    opcode = models.IntegerField(null=True, blank=True)
    provider = models.CharField(max_length=255, null=True, blank=True)

    time_created = models.DateTimeField(null=True, blank=True, db_index=True)

    job_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    printer = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    driver = models.CharField(max_length=255, null=True, blank=True, db_index=True)

    raw = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("server", "record_id")
        indexes = [
            models.Index(fields=["printer", "event_id", "time_created"]),
            models.Index(fields=["job_id", "time_created"]),
            models.Index(fields=["driver", "time_created"]),
        ]

# models.py  (only IncidentRCASummary section shown)

class IncidentRCASummary(models.Model):
    server = models.ForeignKey(PrintServer, on_delete=models.CASCADE, related_name="rcas")

    scope = models.CharField(max_length=20, choices=[("printer", "printer"), ("job", "job")], db_index=True)
    printer = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    job_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    driver = models.CharField(max_length=255, null=True, blank=True)

    incident_type = models.CharField(max_length=255)
    root_cause = models.TextField()
    confidence = models.FloatField()

    # NEW (structure & usability)
    severity = models.CharField(
        max_length=20,
        default="medium",
        choices=[("low", "low"), ("medium", "medium"), ("high", "high"), ("critical", "critical")],
        db_index=True,
    )
    success_rate = models.FloatField(default=100.0, db_index=True)            # %
    next_failure_probability = models.FloatField(default=0.0, db_index=True)  # 0..1
    actionable_recommendation = models.CharField(max_length=255, default="", blank=True)

    evidence = models.JSONField(default=list)
    recommended_actions = models.JSONField(default=list)

    window_start = models.DateTimeField(null=True, blank=True)
    window_end = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["server", "printer", "created_at"]),
            models.Index(fields=["server", "scope", "confidence"]),
            models.Index(fields=["printer", "success_rate"]),
            models.Index(fields=["printer", "severity"]),
        ]
