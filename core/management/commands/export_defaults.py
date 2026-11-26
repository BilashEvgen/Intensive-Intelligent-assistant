from django.core.management.base import BaseCommand

from core.phrases.seed import export_defaults


class Command(BaseCommand):
    help = "Зберігає фрази команд і відповіді з бази в core/fixtures/default_data.json, щоб закомітити файл у git"

    def handle(self, *args, **options):
        phrases, responses = export_defaults()
        self.stdout.write(self.style.SUCCESS(
            f"Збережено фраз команд: {phrases}, відповідей: {responses}"
        ))
