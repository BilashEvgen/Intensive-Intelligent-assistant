
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_discovered_app'),
    ]

    operations = [
        migrations.CreateModel(
            name='App_usage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='Назва застосунку')),
                ('path', models.CharField(max_length=500, unique=True, verbose_name='Шлях')),
                ('launch_count', models.PositiveIntegerField(default=0, verbose_name='Кількість запусків')),
                ('last_used_at', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Останній запуск')),
            ],
        ),
    ]
