import datetime
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Department',
            fields=[
                ('department_id', models.AutoField(primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=100, unique=True, verbose_name='Название')),
                ('location', models.CharField(max_length=120, verbose_name='Расположение')),
            ],
            options={
                'verbose_name': 'подразделение',
                'verbose_name_plural': 'Подразделения',
                'db_table': 'Departments',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Position',
            fields=[
                ('position_id', models.AutoField(primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=100, unique=True, verbose_name='Название')),
                ('salary', models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(1)], verbose_name='Оклад, ₽')),
            ],
            options={
                'verbose_name': 'должность',
                'verbose_name_plural': 'Должности',
                'db_table': 'Positions',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Employee',
            fields=[
                ('employee_id', models.AutoField(primary_key=True, serialize=False)),
                ('full_name', models.CharField(max_length=150, verbose_name='ФИО')),
                ('birth_date', models.DateField(validators=[django.core.validators.MaxValueValidator(datetime.date.today)], verbose_name='Дата рождения')),
                ('hire_date', models.DateField(validators=[django.core.validators.MaxValueValidator(datetime.date.today)], verbose_name='Дата приёма')),
                ('department', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='hr.department', verbose_name='Подразделение')),
                ('position', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='hr.position', verbose_name='Должность')),
            ],
            options={
                'verbose_name': 'сотрудник',
                'verbose_name_plural': 'Сотрудники',
                'db_table': 'Employees',
                'ordering': ['full_name'],
            },
        ),
        migrations.CreateModel(
            name='HRDocument',
            fields=[
                ('document_id', models.AutoField(primary_key=True, serialize=False)),
                ('document_type', models.CharField(choices=[('Приём', 'Приём'), ('Перевод', 'Перевод'), ('Увольнение', 'Увольнение')], max_length=20, verbose_name='Тип приказа')),
                ('document_date', models.DateField(validators=[django.core.validators.MaxValueValidator(datetime.date.today)], verbose_name='Дата приказа')),
                ('reason', models.TextField(verbose_name='Основание')),
                ('employee', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='orders', to='hr.employee', verbose_name='Сотрудник')),
            ],
            options={
                'verbose_name': 'приказ',
                'verbose_name_plural': 'Кадровые приказы',
                'db_table': 'HRDocuments',
                'ordering': ['-document_date', '-pk'],
            },
        ),
    ]
