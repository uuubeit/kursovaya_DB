from datetime import date

from django.db import connection

from .models import ContractSupply, Receipt, Stock


def fetch_rows(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return [tuple(row) for row in cursor.fetchall()]


def joined_rows():
    return fetch_rows("""
        SELECT warehouse_no, part_code, stock_quantity, document_no, receipt_date,
               receipt_quantity, contract_no, planned_quantity, end_date
        FROM dbo.ReceiptDetails
        ORDER BY receipt_date, id
    """)


def receipt_count(year):
    return fetch_rows("""
        SET NOCOUNT ON;
        DECLARE @count bigint;
        EXEC dbo.CountReceiptsByYear @year = %s, @receipt_count = @count OUTPUT;
        SELECT @count;
    """, [year])[0][0]


def task1_sql(year):
    return fetch_rows("""
        SELECT warehouse_no, part_code, document_no, receipt_date, receipt_quantity,
               contract_no, planned_quantity, end_date
        FROM dbo.ReceiptDetails
        WHERE end_date BETWEEN %s AND %s
        ORDER BY receipt_date, id
    """, [date(year, 1, 1), date(year, 12, 31)])


def task1_orm(year):
    receipts = Receipt.objects.select_related("supply").filter(
        supply__end_date__range=(date(year, 1, 1), date(year, 12, 31))
    ).order_by("receipt_date", "id")
    return [
        (r.warehouse_no, r.part_code, r.document_no, r.receipt_date, r.quantity,
         r.contract_no, r.supply.planned_quantity, r.supply.end_date)
        for r in receipts
    ]


def task2_rows(year):
    return fetch_rows("""
        WITH AllYears AS (
            SELECT id, contract_no, part_code, planned_quantity, end_date,
                   SUM(CAST(planned_quantity AS bigint)) OVER (PARTITION BY part_code) AS total_plan
            FROM dbo.ContractSupply
        )
        SELECT contract_no, part_code, planned_quantity, end_date, total_plan,
               ROW_NUMBER() OVER (PARTITION BY part_code ORDER BY end_date, contract_no) AS row_number
        FROM AllYears
        WHERE end_date BETWEEN %s AND %s
        ORDER BY part_code, end_date, contract_no
    """, [date(year, 1, 1), date(year, 12, 31)])


def task3_sql():
    return fetch_rows("""
        SELECT s.warehouse_no, s.part_code, s.unit, s.quantity, s.last_operation_date
        FROM dbo.Stock AS s
        WHERE EXISTS (
            SELECT 1 FROM dbo.ContractSupply AS c
            WHERE c.part_code = s.part_code AND c.planned_quantity > 1000
                AND NOT EXISTS (
                    SELECT 1 FROM dbo.Receipt AS r
                    WHERE r.contract_no = c.contract_no AND r.part_code = c.part_code
                        AND r.unit = c.unit AND r.quantity <= 50
                )
        )
        ORDER BY s.warehouse_no, s.part_code, s.id
    """)


def task3_python():
    rejected = {
        (r.contract_no, r.part_code, r.unit)
        for r in Receipt.objects.all() if r.quantity <= 50
    }
    eligible_parts = {
        c.part_code for c in ContractSupply.objects.all()
        if c.planned_quantity > 1000 and (c.contract_no, c.part_code, c.unit) not in rejected
    }
    return [
        (s.warehouse_no, s.part_code, s.unit, s.quantity, s.last_operation_date)
        for s in Stock.objects.order_by("warehouse_no", "part_code", "id")
        if s.part_code in eligible_parts
    ]

def joined_query_rows():
    return fetch_rows("""
        SELECT r.warehouse_no, r.part_code, s.quantity, r.document_no, r.receipt_date,
               r.quantity, r.contract_no, c.planned_quantity, c.end_date
        FROM dbo.Receipt AS r
        JOIN dbo.Stock AS s ON r.warehouse_no = s.warehouse_no
            AND r.part_code = s.part_code AND r.unit = s.unit
        JOIN dbo.ContractSupply AS c ON r.contract_no = c.contract_no
            AND r.part_code = c.part_code AND r.unit = c.unit
        ORDER BY r.receipt_date, r.id
    """)
