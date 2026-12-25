from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group, Permission
from django.db import transaction
from hr.models import Department, Position, Employee, HRDocument


class Command(BaseCommand):
    help = 'Начальное заполнение базы'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        if Department.objects.exists() or User.objects.exists():
            self.stdout.write('База уже содержит данные. Загрузка пропущена.')
            return
        shops = [Department.objects.create(name=name, location=f'Корпус {i+1}')
                 for i, name in enumerate(['Сборочный', 'Механический', 'Сварочный'])]
        jobs = [Position.objects.create(name=name, salary=pay)
                for name, pay in [('Слесарь',55000), ('Мастер',78000), ('Токарь',65000), ('Сварщик',72000)]]
        for i, name in enumerate(['Орлов Илья Олегович','Соколова Анна Игоревна',
                                  'Белов Иван Павлович','Петрова Елена Олеговна',
                                  'Волков Роман Андреевич','Морозов Пётр Иванович']):
            person = Employee.objects.create(full_name=name, department=shops[i//2],
                position=jobs[[0,1,2,1,3,3][i]], birth_date=f'199{i}-04-11', hire_date=f'202{i}-03-01')
            HRDocument.objects.create(employee=person, document_type='Приём',
                document_date=person.hire_date, reason=f'Трудовой договор №{i+1}')
        HRDocument.objects.create(employee=person, document_type='Увольнение',
                                  document_date='2025-08-15', reason='Заявление сотрудника')
        hr = User.objects.create_user('hr', password='Demo-HR-26', is_staff=True)
        hr.user_permissions.set(Permission.objects.filter(content_type__app_label='hr'))
        chief = User.objects.create_user('chief', password='Demo-Shop-26', is_staff=True)
        chief.groups.add(Group.objects.create(name=f'Цех №{shops[0].pk}'))
