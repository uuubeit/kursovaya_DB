from .forms import current_year
from .queries import (
    joined_query_rows,
    joined_rows,
    receipt_count,
    task1_orm,
    task1_sql,
    task2_rows,
    task3_python,
    task3_sql,
)


def verify():
    """Проверить альтернативы и ожидаемые результаты на свежей загрузке."""
    year = current_year()
    for target, expected in ((year - 1, 1), (year, 6), (year + 1, 1), (year + 2, 0)):
        rows = task1_sql(target)
        assert rows == task1_orm(target), f"Задача 1: SQL и ORM расходятся для {target}"
        assert len(rows) == expected, f"Задача 1: неожиданное число строк для {target}: {rows}"

    rows = task2_rows(year)
    assert [(r[0], r[4], r[5]) for r in rows if r[1] == "A"] == [(101, 2001, 1), (106, 2001, 2)]
    assert len(rows) == 6

    rows = task3_sql()
    assert rows == task3_python(), "Задача 3: SQL и Python расходятся"
    assert [(r[0], r[1]) for r in rows] == [(1, "A"), (1, "C"), (2, "A")]
    assert joined_rows() == joined_query_rows()
    assert receipt_count(year) == 7
    assert receipt_count(year - 1) == 1
    assert receipt_count(year + 1) == 0
    print("Контрольные данные: задачи 1–3, VIEW и процедура прошли проверку.")
