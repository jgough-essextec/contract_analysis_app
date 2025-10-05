"""
Management command to initialize Milvus collections.
"""
from django.core.management.base import BaseCommand
from contracts.services.milvus_client import get_milvus_client


class Command(BaseCommand):
    help = 'Initialize Milvus collections for contract embeddings'

    def handle(self, *args, **options):
        self.stdout.write('Initializing Milvus collections...')

        try:
            client = get_milvus_client()
            collection = client.create_collection()

            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully initialized Milvus collection: {collection.name}'
                )
            )

        except ConnectionError as e:
            self.stdout.write(
                self.style.ERROR(
                    f'Failed to connect to Milvus: {e}\n'
                    'Make sure Milvus is running on the configured host and port.'
                )
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error initializing Milvus: {e}')
            )