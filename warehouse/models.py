from django.db import models
from django.core.validators import MinValueValidator


class Stock(models.Model):
    warehouse_no = models.PositiveIntegerField("Номер склада", validators=[MinValueValidator(1)])
    part_code = models.CharField("Код детали", max_length=32)
    unit = models.CharField("Единица измерения", max_length=16)
    quantity = models.PositiveIntegerField("Остаток", default=0, blank=False)
    last_operation_date = models.DateField("Дата последней операции")

    class Meta:
        managed = False
        db_table = "Stock"
        unique_together = [("warehouse_no", "part_code")]


class ContractSupply(models.Model):
    contract_no = models.PositiveIntegerField("Номер договора", validators=[MinValueValidator(1)])
    part_code = models.CharField("Код детали", max_length=32)
    unit = models.CharField("Единица измерения", max_length=16)
    start_date = models.DateField("Дата начала")
    end_date = models.DateField("Дата завершения")
    planned_quantity = models.PositiveIntegerField("План поставки", validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        "Цена за единицу", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )

    class Meta:
        managed = False
        db_table = "ContractSupply"
        unique_together = [("contract_no", "part_code")]


class Receipt(models.Model):
    warehouse_no = models.PositiveIntegerField("Номер склада", validators=[MinValueValidator(1)])
    document_no = models.PositiveIntegerField("Номер документа", validators=[MinValueValidator(1)])
    contract_no = models.PositiveIntegerField("Номер договора", validators=[MinValueValidator(1)])
    part_code = models.CharField("Код детали", max_length=32)
    unit = models.CharField("Единица измерения", max_length=16)
    quantity = models.PositiveIntegerField("Количество поступления", validators=[MinValueValidator(1)])
    receipt_date = models.DateField("Дата поступления")

    stock = models.ForeignObject(
        Stock, on_delete=models.DO_NOTHING, related_name="+",
        from_fields=("warehouse_no", "part_code", "unit"),
        to_fields=("warehouse_no", "part_code", "unit"),
    )
    supply = models.ForeignObject(
        ContractSupply, on_delete=models.DO_NOTHING, related_name="+",
        from_fields=("contract_no", "part_code", "unit"),
        to_fields=("contract_no", "part_code", "unit"),
    )

    class Meta:
        managed = False
        db_table = "Receipt"
        unique_together = [("warehouse_no", "document_no", "contract_no", "part_code")]
