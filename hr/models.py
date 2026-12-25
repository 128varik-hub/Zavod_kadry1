from datetime import date
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class Department(models.Model):
    department_id = models.AutoField(primary_key=True)
    name = models.CharField('Название', max_length=100, unique=True)
    location = models.CharField('Расположение', max_length=120)

    class Meta:
        db_table = 'Departments'
        verbose_name = 'подразделение'
        verbose_name_plural = 'Подразделения'
        ordering = ['name']

    def __str__(self):
        return self.name


class Position(models.Model):
    position_id = models.AutoField(primary_key=True)
    name = models.CharField('Название', max_length=100, unique=True)
    salary = models.DecimalField('Оклад, ₽', max_digits=10, decimal_places=2,
                                 validators=[MinValueValidator(1)])

    class Meta:
        db_table = 'Positions'
        verbose_name = 'должность'
        verbose_name_plural = 'Должности'
        ordering = ['name']

    def __str__(self):
        return self.name


class Employee(models.Model):
    employee_id = models.AutoField(primary_key=True)
    full_name = models.CharField('ФИО', max_length=150)
    birth_date = models.DateField('Дата рождения', validators=[MaxValueValidator(date.today)])
    hire_date = models.DateField('Дата приёма', validators=[MaxValueValidator(date.today)])
    department = models.ForeignKey(Department, models.PROTECT, verbose_name='Подразделение')
    position = models.ForeignKey(Position, models.PROTECT, verbose_name='Должность')

    class Meta:
        db_table = 'Employees'
        verbose_name = 'сотрудник'
        verbose_name_plural = 'Сотрудники'
        ordering = ['full_name']

    def clean(self):
        if self.birth_date and self.hire_date and self.birth_date >= self.hire_date:
            raise ValidationError({'hire_date': 'Укажите дату позже даты рождения.'})
        if self.pk and self.hire_date and self.orders.filter(document_date__lt=self.hire_date).exists():
            raise ValidationError({'hire_date': 'Есть приказ раньше этой даты. Проверьте приказы.'})

    def __str__(self):
        return f'{self.full_name} №{self.pk}'


class HRDocument(models.Model):
    document_id = models.AutoField(primary_key=True)
    employee = models.ForeignKey(Employee, models.PROTECT, related_name='orders',
                                 verbose_name='Сотрудник')
    document_type = models.CharField('Тип приказа', max_length=20,
                                     choices=[(x, x) for x in ('Приём','Перевод','Увольнение')])
    document_date = models.DateField('Дата приказа', validators=[MaxValueValidator(date.today)])
    reason = models.TextField('Основание')

    class Meta:
        db_table = 'HRDocuments'
        verbose_name = 'приказ'
        verbose_name_plural = 'Кадровые приказы'
        ordering = ['-document_date', '-pk']

    def clean(self):
        if self.employee_id and self.document_date and self.document_date < self.employee.hire_date:
            raise ValidationError({'document_date': 'Дата приказа раньше приёма сотрудника.'})

    def __str__(self):
        return f'{self.document_type} №{self.pk} от {self.document_date}'


class StaffRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'На рассмотрении'
        APPROVED = 'approved', 'Одобрена'
        REJECTED = 'rejected', 'Отклонена'

    employee = models.ForeignKey(Employee, models.PROTECT, verbose_name='Сотрудник')
    source_department = models.ForeignKey(Department, models.PROTECT,
        related_name='outgoing_requests', verbose_name='Исходный цех')
    source_position = models.ForeignKey(Position, models.PROTECT,
        related_name='outgoing_requests', verbose_name='Исходная должность')
    kind = models.CharField('Вид заявки', max_length=20,
        choices=[('Перевод', 'Перевод'), ('Увольнение', 'Увольнение')])
    target_department = models.ForeignKey(Department, models.PROTECT, blank=True,
        null=True, related_name='incoming_requests', verbose_name='Новый цех')
    target_position = models.ForeignKey(Position, models.PROTECT, blank=True,
        null=True, related_name='incoming_requests', verbose_name='Новая должность')
    reason = models.TextField('Основание', max_length=1000)
    author = models.ForeignKey('auth.User', models.PROTECT, related_name='staff_requests')
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey('auth.User', models.PROTECT, null=True, blank=True,
        related_name='reviewed_staff_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    comment = models.TextField('Ответ кадровика', blank=True, max_length=1000)
    order = models.OneToOneField(HRDocument, models.PROTECT, null=True, blank=True)

    class Meta:
        db_table = 'StaffRequests'
        ordering = ['-created_at', '-pk']
        constraints = [models.UniqueConstraint(fields=['employee'],
            condition=models.Q(status='pending'), name='one_pending_staff_request')]

    def __str__(self):
        return f'Заявка №{self.pk}'
