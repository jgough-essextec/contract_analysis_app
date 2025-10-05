"""
Management command to seed default question templates.
"""
from django.core.management.base import BaseCommand
from contracts.models import QuestionTemplate


class Command(BaseCommand):
    help = 'Seed default question templates for contracts'

    def handle(self, *args, **options):
        self.stdout.write('Seeding default question templates...')

        default_questions = [
            "Does this cover limited liability?",
            "Does this cover product sales?",
            "Does this cover warranty?",
            "Does this cover termination?",
            "What is the effective date?"
        ]

        created_count = 0
        for i, question_text in enumerate(default_questions):
            question, created = QuestionTemplate.objects.get_or_create(
                question_text=question_text,
                defaults={'order': i}
            )

            if created:
                created_count += 1
                self.stdout.write(f'Created: "{question_text}"')
            else:
                self.stdout.write(f'Already exists: "{question_text}"')

        self.stdout.write(
            self.style.SUCCESS(
                f'\nSuccessfully created {created_count} new question templates. '
                f'Total questions: {QuestionTemplate.objects.count()}'
            )
        )