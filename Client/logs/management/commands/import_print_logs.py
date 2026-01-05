from datetime import timezone as dt_timezone

from django.core.management.base import BaseCommand
from django.utils import timezone

from logs.models import PrintJob, PrintServer, ImportStatus
from logs.utils.https_fetch import fetch_print_logs_https


class Command(BaseCommand):
    help = "Import all logs returned by HTTPS API from all enabled servers; insert only those not already in DB."

    def add_arguments(self, parser):
        parser.add_argument("--max-events", type=int, default=100000)

    def handle(self, *args, **options):
        max_events = options["max_events"]

        ImportStatus.touch_run()

        servers = PrintServer.objects.filter(enabled=True)
        if not servers.exists():
            self.stdout.write(self.style.WARNING("No enabled PrintServer found."))
            return

        grand_created = 0
        grand_existing = 0
        grand_bad_dt = 0
        grand_db_err = 0

        for server in servers:
            self.stdout.write(self.style.NOTICE(f"Fetching from {server.name} ({server.host}) via HTTPS..."))

            try:
                logs = fetch_print_logs_https(server.host, max_events=max_events)
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Failed to fetch from {server.host}: {e}"))
                ImportStatus.touch_error(f"{server.host}: {e}")
                continue

            # Optional: chronological order
            logs.sort(key=lambda l: l.get("time_created") or timezone.now())

            created = existing = bad_dt = db_err = 0

            for log in logs:
                dt = log.get("time_created")
                if dt is None:
                    bad_dt += 1
                    continue

                # force aware UTC
                if timezone.is_naive(dt):
                    dt = dt.replace(tzinfo=dt_timezone.utc)
                else:
                    dt = dt.astimezone(dt_timezone.utc)

                # Safe numeric parsing
                def _to_int(v):
                    try:
                        return int(v or 0)
                    except (TypeError, ValueError):
                        return 0

                size_bytes = _to_int(log.get("size_bytes"))
                pages = _to_int(log.get("pages"))

                try:
                    obj, was_created = PrintJob.objects.get_or_create(
                        server=server,
                        remote_host=server.host,
                        time_created=dt,
                        job_id=log.get("job_id"),
                        printer=log.get("printer"),
                        defaults={
                            "event_id": _to_int(log.get("event_id")),
                            "document": log.get("document"),
                            "user": log.get("user"),
                            "client": log.get("client"),
                            "port_or_queue": log.get("port_or_queue"),
                            "size_bytes": size_bytes,
                            "pages": pages,
                        },
                    )
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"DB error, skipping one event: {e}"))
                    db_err += 1
                    continue

                if was_created:
                    created += 1
                else:
                    existing += 1

            self.stdout.write(self.style.SUCCESS(
                f"{server.name} ({server.host}) -> Created={created}, Existing={existing}, BadDT={bad_dt}, DBErr={db_err}"
            ))

            grand_created += created
            grand_existing += existing
            grand_bad_dt += bad_dt
            grand_db_err += db_err

        ImportStatus.touch_success()
        self.stdout.write(self.style.SUCCESS(
            f"Done. Created={grand_created}, Existing={grand_existing}, BadDT={grand_bad_dt}, DBErr={grand_db_err}"
        ))
