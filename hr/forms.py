from django import forms
from .models import Employee, StaffRequest


class RequestForm(forms.ModelForm):
    class Meta:
        model = StaffRequest
        fields = ['employee', 'kind', 'target_department', 'target_position', 'reason']
        widgets = {'reason': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Объясните причину заявки'})}

    def __init__(self, *args, people, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = people

    def clean(self):
        data = super().clean()
        employee = data.get('employee')
        if employee and StaffRequest.objects.filter(employee=employee, status='pending').exists():
            self.add_error('employee', 'По сотруднику уже есть заявка на рассмотрении.')
        if data.get('kind') == 'Перевод':
            if not data.get('target_department') or not data.get('target_position'):
                raise forms.ValidationError('Для перевода выберите новый цех и должность.')
            if employee and data['target_department'] == employee.department and data['target_position'] == employee.position:
                raise forms.ValidationError('Новый цех или должность должны отличаться от текущих.')
        else:
            data['target_department'] = None
            data['target_position'] = None
        return data


class DecisionForm(forms.Form):
    decision = forms.ChoiceField(label='Решение', choices=[('approved', 'Одобрить'), ('rejected', 'Отклонить')])
    comment = forms.CharField(label='Комментарий кадровика', required=False, max_length=1000,
        widget=forms.Textarea(attrs={'rows': 3}))

    def clean(self):
        data = super().clean()
        if data.get('decision') == 'rejected' and not data.get('comment'):
            self.add_error('comment', 'Укажите причину отказа.')
        return data
