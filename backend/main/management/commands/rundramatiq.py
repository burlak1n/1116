"""
Management command to run Dramatiq workers.
This is a wrapper around django-dramatiq's rundramatiq command.
"""

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Run Dramatiq worker"

    def add_arguments(self, parser):
        parser.add_argument(
            "--threads",
            type=int,
            default=8,
            help="Number of worker threads (default: 8)",
        )
        parser.add_argument(
            "--processes",
            type=int,
            default=1,
            help="Number of worker processes (default: 1)",
        )

    def handle(self, *args, **options):
        threads = options["threads"]
        processes = options["processes"]

        self.stdout.write(
            self.style.SUCCESS(
                f"Starting Dramatiq worker with {processes} process(es) and {threads} thread(s)"
            )
        )

        try:
            # Call django-dramatiq's built-in rundramatiq command
            call_command(
                "rundramatiq",
                threads=threads,
                processes=processes,
                verbosity=options.get("verbosity", 1),
            )

        except ImportError:
            self.stdout.write(
                self.style.ERROR(
                    "Dramatiq is not installed. Please install it with: pip install dramatiq[redis] django-dramatiq"
                )
            )
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nWorker stopped by user"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error running Dramatiq worker: {e}"))
            raise
