# Задача 3

Пусть S — остатки склада, C — договорные поставки, R — поступления. Имена атрибутов совпадают с колонками базы. Ключ поставки в условии связи обозначим K = (contract_no, part_code, unit).

## Реляционная алгебра

- P = σ_{planned_quantity > 1000}(C).
- B = π_{C.K}(P AS C ⋈_{C.K = R.K} σ_{quantity ≤ 50}(R)).
- G = π_K(P) − B.
- Ответ = π_{S.warehouse_no, S.part_code, S.unit, S.quantity, S.last_operation_date}(S ⋈_{S.part_code = G.part_code} G).

Разность исключает отдельные поставки с хотя бы одним поступлением ≤ 50. Проекция оставляет каждый складской остаток один раз, даже когда подходит несколько поставок детали.

## Реляционное исчисление кортежей

```text
{ ⟨s.warehouse_no, s.part_code, s.unit, s.quantity, s.last_operation_date⟩ |
  S(s) ∧ ∃c (C(c) ∧ c.part_code = s.part_code ∧ c.planned_quantity > 1000 ∧
              ∀r ((R(r) ∧ r.contract_no = c.contract_no ∧ r.part_code = c.part_code
                        ∧ r.unit = c.unit) → r.quantity > 50)) }
```

Импликация истинна для каждого кортежа при отсутствии связанных поступлений. Проверка охватывает все склады.

## Исполняемые формы

В `warehouse/queries.py` функция `task3_sql` выражает кванторы через `EXISTS` и `NOT EXISTS`. Функция `task3_python` поэлементно собирает ключи поставок, у которых есть поступление ≤ 50, затем отбирает детали и их остатки. Обе формы сортируют результат по складу, коду детали и id.
