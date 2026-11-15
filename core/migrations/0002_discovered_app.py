
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Discovered_app',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='Назва застосунку')),
                ('path', models.CharField(max_length=500, verbose_name='Шлях')),
                ('added_at', models.DateTimeField(auto_now_add=True, verbose_name='Поле знайдено')),
            ],
            options={
                'unique_together': {('name', 'path')},
            },
        ),
    ]
