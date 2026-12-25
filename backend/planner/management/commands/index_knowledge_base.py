
from django.core.management.base import BaseCommand, CommandError

from planner.services.rag.indexing_service import index_knowledge_base


class Command(BaseCommand):
    help = "Index travel knowledge documents into ChromaDB."

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.NOTICE("Starting knowledge-base indexing...")
        )

        try:
            result = index_knowledge_base()

        except Exception as error:
            raise CommandError(
                f"Knowledge-base indexing failed: {error}"
            ) from error

        if result["status"] == "empty":
            self.stdout.write(
                self.style.WARNING(
                    "No knowledge documents were found to index."
                )
            )
            return

        self.stdout.write(
            self.style.SUCCESS(
                "Knowledge-base indexing completed successfully!"
            )
        )

        self.stdout.write(
            f"Documents loaded: {result['documents_loaded']}"
        )

        self.stdout.write(
            f"Chunks created: {result['chunks_created']}"
        )

        self.stdout.write(
            f"Chunks stored: {result['chunks_stored']}"
        )
