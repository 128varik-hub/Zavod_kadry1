import csv
from collections import Counter
from datetime import date
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import OuterRef, Subquery, Q
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from .models import Department, Employee, HRDocument, StaffRequest
from .forms import RequestForm, DecisionForm


def is_editor(user):
    return user.has_perm('hr.change_employee') and user.has_perm('hr.add_hrdocument')


def allowed_departments(user):
    if is_editor(user):
        return Department.objects.all()
    names = set(user.groups.values_list('name', flat=True))
    return [d for d in Department.objects.all() if f'Цех №{d.pk}' in names]


def with_status(people):
    latest = HRDocument.objects.filter(employee=OuterRef('pk')).values('document_type')[:1]
    return people.select_related('department', 'position').annotate(last_order=Subquery(latest))


@staff_member_required
def dashboard(request):
    editor = is_editor(request.user)
    departments = allowed_departments(request.user)
    selected = request.GET.get('dept', '')
    query = request.GET.get('q', '').strip()
    people = with_status(Employee.objects.filter(department__in=departments))
    if selected:
        people = people.filter(department_id=int(selected)) if selected.isdecimal() and len(selected)<10 else people.none()
    sort = request.GET.get('sort', '')
    if sort in ('-hire_date', 'position__name', 'full_name'):
        people = people.order_by(sort)
    rows = [p for p in people if query.casefold() in p.full_name.casefold()]
    active = [p for p in rows if p.last_order != 'Увольнение']
    salaries = [p.position.salary for p in active]
    if 'csv' in request.GET:
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="staff.csv"'
        response.write('\ufeff')
        writer = csv.writer(response, delimiter=';')
        writer.writerow(['ФИО','Цех','Должность','Дата приёма'] + (['Оклад, ₽'] if editor else []))
        for p in active:
            fields = [p.full_name, p.department.name, p.position.name]
            writer.writerow([("'" + v if v.lstrip().startswith(('=', '+', '-', '@')) else v)
                             for v in fields] + [p.hire_date] + ([p.position.salary] if editor else []))
        return response
    return render(request, 'dashboard.html', dict(
        editor=editor, departments=departments, selected=selected, q=query, sort=sort,
        rows=rows, count=len(active), low=min(salaries, default=0), high=max(salaries, default=0),
        avg=sum(salaries)/len(salaries) if salaries else 0,
        job_counts=sorted(Counter(p.position.name for p in active).items()),
        pending_count=request_queryset(request.user).filter(status='pending').count()))


def request_queryset(user):
    records = StaffRequest.objects.select_related(
        'employee', 'source_department', 'source_position', 'target_department',
        'target_position', 'author', 'reviewed_by', 'order')
    if is_editor(user):
        return records
    return records.filter(author=user, source_department__in=allowed_departments(user))


@staff_member_required
def requests_list(request):
    records = request_queryset(request.user)
    status = request.GET.get('status', '')
    if status in StaffRequest.Status.values:
        records = records.filter(status=status)
    return render(request, 'requests_list.html', {
        'editor': is_editor(request.user), 'records': records, 'status': status})


@staff_member_required
@require_http_methods(['GET', 'POST'])
def request_create(request):
    departments = allowed_departments(request.user)
    if is_editor(request.user) or not departments:
        raise PermissionDenied
    people = with_status(Employee.objects.filter(department__in=departments)).filter(
        Q(last_order__isnull=True) | ~Q(last_order='Увольнение'))
    form = RequestForm(request.POST if request.method == 'POST' else None, people=people)
    if request.method == 'POST' and form.is_valid():
        record = form.save(commit=False)
        employee = record.employee
        record.source_department = employee.department
        record.source_position = employee.position
        record.author = request.user
        try:
            with transaction.atomic():
                record.save()
        except IntegrityError:
            form.add_error('employee', 'По сотруднику уже существует открытая заявка.')
        else:
            return redirect('requests_list')
    return render(request, 'request_create.html', {'form': form})


@staff_member_required
@require_http_methods(['GET', 'POST'])
def request_review(request, pk):
    if not is_editor(request.user):
        raise PermissionDenied
    record = get_object_or_404(request_queryset(request.user), pk=pk)
    form = DecisionForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            record = get_object_or_404(StaffRequest.objects.select_for_update(), pk=pk)
            if record.status != 'pending':
                form.add_error(None, 'Заявка уже рассмотрена.')
            else:
                employee = record.employee
                decision = form.cleaned_data['decision']
                if decision == 'approved':
                    latest = employee.orders.first()
                    if (employee.department_id != record.source_department_id
                        or employee.position_id != record.source_position_id
                        or (latest and latest.document_type == 'Увольнение')
                        or employee.hire_date > date.today()):
                        form.add_error(None, 'Данные сотрудника изменились. Отклоните заявку и запросите новую.')
                    else:
                        order = HRDocument.objects.create(employee=employee,
                            document_type=record.kind, document_date=date.today(),
                            reason=f'Заявка №{record.pk}. {record.reason}')
                        if record.kind == 'Перевод':
                            employee.department = record.target_department
                            employee.position = record.target_position
                            employee.save(update_fields=['department', 'position'])
                        record.order = order
                if not form.errors:
                    record.status = decision
                    record.comment = form.cleaned_data['comment']
                    record.reviewed_by = request.user
                    record.reviewed_at = timezone.now()
                    record.save()
                    return redirect('requests_list')
    return render(request, 'request_review.html', {'record': record, 'form': form})
