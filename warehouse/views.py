import logging
from urllib.parse import urlencode

from django.db import DatabaseError, IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe

from . import queries
from .forms import ReceiptForm, StockForm, SupplyForm, Task1Form, Task3Form, YearForm, current_year

logger = logging.getLogger(__name__)
SERVER_ERROR = "Ошибка обращения к базе данных. Повторите попытку позже."

TABLES = {
    "stock": ("Остатки деталей на складах", StockForm,
              StockForm.Meta.fields),
    "receipts": ("Документы поступления", ReceiptForm,
                 ("warehouse_no", "document_no", "contract_no", "part_code", "unit", "quantity", "receipt_date")),
    "supplies": ("Договорные поставки", SupplyForm,
                 SupplyForm.Meta.fields),
}

TASK1_COLUMNS = ("Склад", "Код детали", "Документ", "Дата поступления", "Количество поступления",
                 "Договор", "План поставки", "Дата завершения")
JOINED_COLUMNS = (*TASK1_COLUMNS[:2], "Остаток", *TASK1_COLUMNS[2:])
TASK2_COLUMNS = ("Договор", "Код детали", "План поставки", "Дата завершения", "Общий план", "Номер по детали")
TASK3_COLUMNS = ("Склад", "Код детали", "Единица измерения", "Остаток", "Дата последней операции")


def table_config(table):
    try:
        return TABLES[table]
    except KeyError:
        raise Http404("Таблица не найдена.") from None


def table_context(table):
    label, form_class, fields = table_config(table)
    model = form_class.Meta.model
    return {
        "key": table,
        "label": label,
        "columns": [model._meta.get_field(field).verbose_name for field in fields],
        "rows": [
            {
                "cells": [getattr(row, field) for field in fields],
                "edit_url": reverse("table_edit", kwargs={"table": table, "id": row.pk}),
            }
            for row in model.objects.order_by("id")
        ],
        "create_url": reverse("table_create", kwargs={"table": table}),
    }


def render_rows(request, template, columns, load_rows, **context):
    context.update(columns=list(columns), rows=[])
    if load_rows is not None:
        try:
            context["rows"] = [{"cells": cells} for cells in load_rows()]
        except DatabaseError:
            logger.exception("Could not load rows for %s", template)
            context["server_error"] = SERVER_ERROR
            return render(request, template, context, status=503)
    return render(request, template, context)


def procedure_context(request, run):
    form = YearForm(request.GET if run else None)
    context = {"form": form, "year": current_year(), "result": None}
    if run and form.is_valid():
        context["year"] = form.cleaned_data["year"]
        try:
            context["result"] = queries.receipt_count(context["year"])
        except DatabaseError:
            logger.exception("Could not execute receipt count")
            context["server_error"] = SERVER_ERROR
    return context


@require_safe
def home(request):
    procedure_data = procedure_context(request, "year" in request.GET)
    context = {
        "procedure_form": procedure_data["form"],
        "year": procedure_data["year"],
        "result": procedure_data["result"],
        "procedure_error": procedure_data.get("server_error"),
    }
    try:
        context["tables"] = [table_context(table) for table in TABLES]
    except DatabaseError:
        logger.exception("Could not load home tables")
        context["server_error"] = SERVER_ERROR
    status = 503 if context.get("server_error") or context["procedure_error"] else 200
    return render(request, "home.html", context, status=status)


@require_safe
def table_list(request):
    table = request.GET.get("table", "stock")
    table_config(table)
    context = {"selected_table": table, "table_options": [(key, spec[0]) for key, spec in TABLES.items()]}
    try:
        context.update(table_context(table))
    except DatabaseError:
        logger.exception("Could not load table")
        context["server_error"] = SERVER_ERROR
        return render(request, "tables.html", context, status=503)
    return render(request, "tables.html", context)


@require_http_methods(["GET", "HEAD", "POST"])
def table_form(request, table, id=None):
    label, form_class, _ = table_config(table)
    cancel_url = reverse("table_list") + "?" + urlencode({"table": table})
    data = request.POST if request.method == "POST" else None
    status = 200
    form = form_class(data)
    try:
        if id is not None:
            form = form_class(data, instance=get_object_or_404(form_class.Meta.model, pk=id))
        if data is not None and form.is_valid():
            try:
                with transaction.atomic():
                    form.save(commit=False).save(force_insert=id is None, force_update=id is not None)
            except IntegrityError:
                form.add_error(None, "Запись нарушает ограничения базы данных. Проверьте ключи и связанные записи.")
            except DatabaseError as error:
                if "(50001)" not in str(error):
                    raise
                form.add_error("unit", "У детали уже есть поставка с другой единицей измерения.")
            else:
                return redirect(cancel_url)
    except DatabaseError:
        logger.exception("Could not process table form")
        if not form.is_bound:
            form = form_class({})
        form.add_error(None, SERVER_ERROR)
        status = 503
    return render(request, "table_form.html", {
        "table_label": label, "form": form, "cancel_url": cancel_url,
    }, status=status)


@require_safe
def joined(request):
    source = request.GET.get("source", "joined")
    loaders = {"joined": queries.joined_query_rows, "view": queries.joined_rows}
    loader = loaders.get(source)
    context = {"selected_source": source}
    if loader is None:
        context["page_error"] = "Выберите источник «Объединённый запрос» или «VIEW»."
    return render_rows(request, "joined.html", JOINED_COLUMNS, loader, **context)


@require_safe
def view_page(request):
    return render_rows(request, "view.html", JOINED_COLUMNS, queries.joined_rows)


@require_safe
def procedure(request):
    context = procedure_context(request, True)
    return render(request, "procedure.html", context, status=503 if context.get("server_error") else 200)


@require_safe
def task1(request):
    form = Task1Form(request.GET or None)
    year, method = current_year(), "sql"
    loader = None
    if not form.is_bound or form.is_valid():
        if form.is_bound:
            year, method = form.cleaned_data["year"], form.cleaned_data["method"]
        query = {"sql": queries.task1_sql, "orm": queries.task1_orm}[method]
        loader = lambda: query(year)
    return render_rows(request, "task1.html", TASK1_COLUMNS, loader, year=year, method=method, form=form)


@require_safe
def task2(request):
    year = current_year()
    return render_rows(request, "task2.html", TASK2_COLUMNS, lambda: queries.task2_rows(year), year=year)


@require_safe
def task3(request):
    form = Task3Form(request.GET or None)
    method = "sql"
    loader = None
    if not form.is_bound or form.is_valid():
        if form.is_bound:
            method = form.cleaned_data["method"]
        loader = {"sql": queries.task3_sql, "python": queries.task3_python}[method]
    return render_rows(request, "task3.html", TASK3_COLUMNS, loader, method=method, form=form)
