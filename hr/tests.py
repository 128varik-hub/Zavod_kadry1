from django.test import TestCase
from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from .models import Employee, Department


class FactoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('demo')

    def test_guest(self):
        self.assertEqual(self.client.get('/').status_code, 302)
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)

    def test_chief(self):
        self.client.login(username='chief', password='Demo-Shop-26')
        self.assertEqual(self.client.get('/').context['count'], 2)
        self.assertEqual(self.client.get('/?dept=2').context['count'], 0)
        self.assertEqual(self.client.get('/admin/hr/employee/').status_code, 403)
        self.assertNotContains(self.client.get('/?csv='), 'Оклад')

    def test_dashboard(self):
        self.client.login(username='hr', password='Demo-HR-26')
        response = self.client.get('/')
        self.assertEqual(response.context['count'], 5)
        self.assertEqual(response.context['avg'], 69600)
        self.assertContains(self.client.get('/?q=орлов'), 'Орлов')
        self.assertNotContains(self.client.get('/?csv='), 'Морозов')
        for model in ('employee','department','position','hrdocument'):
            self.assertEqual(self.client.get(f'/admin/hr/{model}/add/').status_code, 200)

    def test_constraints(self):
        with self.assertRaises(ProtectedError):
            Department.objects.first().delete()
        employee = Employee.objects.first()
        employee.birth_date = employee.hire_date
        with self.assertRaises(ValidationError):
            employee.full_clean()

    def test_request_transfer(self):
        from .models import StaffRequest, Position
        person = Employee.objects.get(full_name='Орлов Илья Олегович')
        target = Department.objects.get(name='Механический')
        position = Position.objects.get(name='Токарь')
        self.client.login(username='chief', password='Demo-Shop-26')
        self.assertEqual(self.client.get('/requests/new/').status_code, 200)
        data = dict(employee=person.pk, kind='Перевод', target_department=target.pk,
                    target_position=position.pk, reason='Нужно усилить цех')
        self.assertEqual(self.client.post('/requests/new/', data).status_code, 302)
        record = StaffRequest.objects.get()
        self.assertEqual(self.client.get(f'/requests/{record.pk}/review/').status_code, 403)
        self.assertEqual(self.client.post('/requests/new/', data).status_code, 200)
        self.assertEqual(StaffRequest.objects.count(), 1)
        self.client.login(username='hr', password='Demo-HR-26')
        self.assertContains(self.client.get('/requests/'), 'Нужно усилить цех')
        self.assertEqual(self.client.post(f'/requests/{record.pk}/review/',
            {'decision':'approved','comment':'Согласовано'}).status_code, 302)
        record.refresh_from_db()
        person.refresh_from_db()
        self.assertEqual(record.status, 'approved')
        self.assertEqual(person.department_id, target.pk)
        self.assertEqual(person.position_id, position.pk)
        self.assertEqual(record.order.document_type, 'Перевод')
        self.assertEqual(self.client.post(f'/requests/{record.pk}/review/',
            {'decision':'approved'}).status_code, 200)
        self.assertEqual(person.orders.count(), 2)
        self.client.login(username='chief', password='Demo-Shop-26')
        self.assertContains(self.client.get('/requests/'), 'Одобрена')
        self.assertNotContains(self.client.get('/'), person.full_name)
        self.assertEqual(self.client.get('/').context['count'], 1)

    def test_request_rejection_and_dismissal(self):
        from .models import StaffRequest
        person = Employee.objects.get(full_name='Орлов Илья Олегович')
        outside = Employee.objects.get(full_name='Белов Иван Павлович')
        self.client.login(username='chief', password='Demo-Shop-26')
        self.assertEqual(self.client.post('/requests/new/', {
            'employee':outside.pk,'kind':'Увольнение','reason':'Тест'}).status_code, 200)
        self.assertFalse(StaffRequest.objects.exists())
        self.client.post('/requests/new/', {
            'employee':person.pk,'kind':'Увольнение','reason':'Заявление сотрудника'})
        record = StaffRequest.objects.get()
        self.client.login(username='hr', password='Demo-HR-26')
        url = f'/requests/{record.pk}/review/'
        self.assertEqual(self.client.post(url, {'decision':'rejected'}).status_code, 200)
        self.assertEqual(self.client.post(url, {
            'decision':'rejected','comment':'Требуется уточнение'}).status_code, 302)
        record.refresh_from_db()
        self.assertEqual(record.status,'rejected')
        self.assertIsNone(record.order)
        self.client.login(username='chief', password='Demo-Shop-26')
        self.assertContains(self.client.get('/requests/'), 'Требуется уточнение')
        self.assertEqual(self.client.post('/requests/new/', {
            'employee':person.pk,'kind':'Увольнение','reason':'Основание подтверждено'}).status_code, 302)
        record = StaffRequest.objects.get(status='pending')
        self.client.login(username='hr', password='Demo-HR-26')
        self.assertEqual(self.client.post(f'/requests/{record.pk}/review/',
            {'decision':'approved'}).status_code, 302)
        self.assertEqual(self.client.get('/').context['count'], 4)
        self.client.login(username='chief', password='Demo-Shop-26')
        csv = self.client.get('/?csv=').content.decode()
        self.assertNotIn(person.full_name, csv)
        self.assertNotIn('Оклад', csv)

    def test_transfer_without_orders(self):
        from .models import StaffRequest, Position
        person = Employee.objects.create(
            full_name='Андреев Максим Сергеевич', birth_date='1995-01-10',
            hire_date='2025-01-15', department=Department.objects.get(name='Сборочный'),
            position=Position.objects.get(name='Слесарь'))
        target = Department.objects.get(name='Механический')
        self.client.login(username='chief', password='Demo-Shop-26')
        self.assertContains(self.client.get('/requests/new/'), person.full_name)
        result = self.client.post('/requests/new/', dict(
            employee=person.pk, kind='Перевод', target_department=target.pk,
            target_position=person.position_id, reason='Смена подразделения'))
        self.assertEqual(result.status_code, 302)
        record = StaffRequest.objects.get(employee=person)
        self.client.login(username='hr', password='Demo-HR-26')
        result = self.client.post(f'/requests/{record.pk}/review/', {'decision':'approved'})
        self.assertEqual(result.status_code, 302)
        person.refresh_from_db()
        self.assertEqual(person.department_id, target.pk)
        self.assertEqual(person.orders.get().document_type, 'Перевод')
