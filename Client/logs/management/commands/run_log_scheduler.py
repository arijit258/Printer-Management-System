import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from django.conf import settings
from django.core.management import BaseCommand, call_command

logger = logging.getLogger(__name__)


def run_import_job():
    logger.info("Starting scheduled import_print_logs job...")
    try:
        call_command("import_print_logs", max_events=100000)
        logger.info("Finished scheduled import_print_logs job.")
    except Exception as e:
        logger.exception(f"Error during scheduled import_print_logs: {e}")


class Command(BaseCommand):
    help = "Run APScheduler worker that periodically imports logs from all enabled print servers."

    def handle(self, *args, **options):
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )

        self.stdout.write(self.style.SUCCESS("Starting APScheduler for print log import..."))

        tz = getattr(settings, "TIME_ZONE", "UTC")
        scheduler = BlockingScheduler(timezone=tz)

        scheduler.add_job(
            run_import_job,
            trigger="interval",
            minutes=10,
            id="import_print_logs_job",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        self.stdout.write(self.style.NOTICE("Running initial import_print_logs job (startup run)..."))
        run_import_job()

        try:
            scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            self.stdout.write(self.style.WARNING("Scheduler stopped."))
            scheduler.shutdown()
