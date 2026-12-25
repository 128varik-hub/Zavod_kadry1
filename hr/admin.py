from django.contrib import admin
from .models import Department, Position, Employee, HRDocument

admin.site.site_header = 'Завод / Кадры'
admin.site.site_title = 'Кадры'
admin.site.site_url = '/'


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'location')
    search_fields = ('name', 'location')


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ('name', 'salary')
    search_fields = ('name',)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'employee_id', 'department', 'position', 'hire_date')
    list_filter = ('department', 'position', 'hire_date')
    search_fields = ('full_name',)
    list_select_related = ('department','position')


@admin.register(HRDocument)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('document_id', 'employee', 'document_type', 'document_date', 'reason')
    list_filter = ('document_type', 'document_date', 'employee__department')
    search_fields = ('employee__full_name', 'reason')
    autocomplete_fields = ('employee',)
