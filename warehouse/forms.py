from django import forms
from django.utils import timezone

from .models import ContractSupply, Receipt, Stock


def current_year():
    return timezone.localdate().year


class YearForm(forms.Form):
    year = forms.IntegerField(label="Год", min_value=1, max_value=9999, required=False, initial=current_year,
        widget=forms.TextInput(attrs={"inputmode": "numeric"}),
    )

    def clean_year(self):
        return self.cleaned_data["year"] or current_year()


class Task1Form(YearForm):
    method = forms.ChoiceField(
        label="Способ расчёта", choices=[("sql", "SQL"), ("orm", "ORM")], initial="sql", required=False
    )

    def clean_method(self):
        return self.cleaned_data["method"] or "sql"


class Task3Form(forms.Form):
    method = forms.ChoiceField(
        label="Способ расчёта", choices=[("sql", "SQL"), ("python", "Python")], initial="sql", required=False
    )

    def clean_method(self):
        return self.cleaned_data["method"] or "sql"


def date_input():
    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


class StockForm(forms.ModelForm):
    class Meta:
        model = Stock
        fields = ("warehouse_no", "part_code", "unit", "quantity", "last_operation_date")
        widgets = {"last_operation_date": date_input()}


class SupplyForm(forms.ModelForm):
    class Meta:
        model = ContractSupply
        fields = ("contract_no", "part_code", "unit", "start_date", "end_date", "planned_quantity", "unit_price")
        widgets = {"start_date": date_input(), "end_date": date_input()}

    def clean(self):
        data = super().clean()
        start, end = data.get("start_date"), data.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "Дата завершения должна быть не раньше даты начала.")
        if data.get("part_code") and data.get("unit"):
            supplies = ContractSupply.objects.filter(part_code=data["part_code"]).exclude(pk=self.instance.pk)
            if supplies.exclude(unit=data["unit"]).exists():
                self.add_error("unit", "У детали уже есть поставка с другой единицей измерения.")
        return data


class ReceiptForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ("warehouse_no", "document_no", "contract_no", "part_code", "quantity", "receipt_date")
        widgets = {"receipt_date": date_input()}

    def clean(self):
        data = super().clean()
        part = data.get("part_code")
        if not part:
            return data
        stock = supply = None
        if data.get("warehouse_no"):
            stock = Stock.objects.filter(warehouse_no=data["warehouse_no"], part_code=part).first()
            if stock is None:
                self.add_error("warehouse_no", "Для детали нет остатка на указанном складе.")
        if data.get("contract_no"):
            supply = ContractSupply.objects.filter(contract_no=data["contract_no"], part_code=part).first()
            if supply is None:
                self.add_error("contract_no", "В указанном договоре нет поставки этой детали.")
        if stock and supply:
            if stock.unit != supply.unit:
                self.add_error("part_code", "Единицы измерения остатка и поставки должны совпадать.")
            else:
                self.instance.unit = supply.unit
        return data
