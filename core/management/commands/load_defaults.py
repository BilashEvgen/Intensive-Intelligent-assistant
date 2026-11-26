from django.core.management.base import BaseCommand

from core.phrases.seed import load_defaults


class Command(BaseCommand):
    help = "Завантажує стандартні фрази команд і відповіді з core/fixtures/default_data.json (повторний запуск безпечний)"

    def handle(self, *args, **options):
        phrases, responses = load_defaults()
        self.stdout.write(self.style.SUCCESS(
            f"Додано фраз команд: {phrases}, відповідей: {responses}"
        ))
