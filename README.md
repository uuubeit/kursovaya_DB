# Учёт поставок деталей и складских остатков

Курсовая работа по дисциплине «Базы данных». Вариант 11. Автор — Пузырев Игорь Андреевич.

Веб-приложение на Django работает с базой Microsoft SQL Server. Оно хранит складские остатки, договорные поставки и фактические поступления. На сайте можно просматривать и редактировать три таблицы, открывать объединённое представление и получать число поступлений за выбранный год.

## Задачи варианта

| Задача | Реализация |
|---|---|
| Поступления по году завершения поставки | Параметризованный SQL и обход объектов Django ORM |
| Общий план и порядок поставок | Оконные функции SUM и ROW_NUMBER |
| Остатки по условиям поставки | Кванторный SQL и поэлементная обработка на Python. Формулы РА и РИК в sql/task3.md |

## Структура проекта

- `sql/` — схема базы, загрузка контрольных данных, проверки и формальные решения задачи 3.
- `warehouse/` — модели, формы, запросы и обработчики Django.
- `templates/` и `static/` — страницы и оформление сайта.
- `docker/` и `start.ps1` — локальный Docker-стенд.

## Локальный запуск на настроенном компьютере

Для этого способа нужны Docker Desktop и подготовленные Linux-зависимости в .venv/linux. После чистого клонирования используй ручной запуск из следующего раздела. На подготовленном компьютере выполни в PowerShell:

```powershell
.\start.ps1
```

После сообщения `Ready` откройте [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Скрипт запускает Docker Desktop при необходимости. Контейнер открывает только веб-порт на localhost. SQL Server хранит данные в томе `kursach-v11-data`. Для остановки приложения выполните `docker stop kursach-v11-local`; следующий запуск использует ту же базу.

## Ручная настройка для другой среды

Нужны Python 3.10+, SQL Server 2017+, ODBC Driver 18 for SQL Server и sqlcmd. Создай пустую учебную базу. Для свежего клона выполни:

```powershell
git clone https://github.com/uuubeit/kursovaya_DB.git
cd kursovaya_DB
```

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Задай переменные окружения в том же окне PowerShell. Пример для локального SQL Server с SQL-аутентификацией:

```powershell
$env:DB_NAME = 'Kursach'
$env:DB_HOST = 'localhost'
$env:DB_USER = 'имя_пользователя'
$env:DB_PASSWORD = Read-Host 'Пароль SQL Server' -MaskInput
$env:DB_EXTRA_PARAMS = 'TrustServerCertificate=yes'
$env:DJANGO_SECRET_KEY = [guid]::NewGuid().ToString('N')
$env:DJANGO_DEBUG = '1'
```


| Переменная | Значение |
|---|---|
| DB_NAME | Имя учебной базы |
| DB_HOST | Имя хоста или адрес SQL Server |
| DB_PORT | Порт TCP, если нужен |
| DB_USER, DB_PASSWORD | Учётные данные SQL Server. Для встроенной аутентификации оставьте обе переменные пустыми |
| DB_DRIVER | Имя установленного ODBC-драйвера, по умолчанию ODBC Driver 18 for SQL Server |
| DB_EXTRA_PARAMS | Дополнительные параметры ODBC, например `TrustServerCertificate=yes` для локального стенда с самоподписанным сертификатом |
| DJANGO_SECRET_KEY | Случайный секрет для приложения |
| DJANGO_DEBUG | `1` для локальной разработки |
| DJANGO_ALLOWED_HOSTS | Хосты через запятую, по умолчанию `localhost,127.0.0.1` |
| DJANGO_TIME_ZONE | Часовой пояс приложения, по умолчанию `Europe/Moscow` |

Ниже приведён запуск с SQL-аутентификацией. Для Windows-аутентификации передайте `-E` вместо `-U $env:DB_USER`. SQLCMDPASSWORD передаёт пароль без аргумента командной строки.

```powershell
$env:SQLCMDPASSWORD = $env:DB_PASSWORD
$server = $env:DB_HOST
if ($env:DB_PORT) { $server = "$server,$env:DB_PORT" }

sqlcmd -b -S $server -d $env:DB_NAME -U $env:DB_USER -f 65001 -i sql/01_schema.sql
sqlcmd -b -S $server -d $env:DB_NAME -U $env:DB_USER -f 65001 -i sql/02_seed.sql
```

Примените скрипты по порядку один раз к пустой базе. Прервитесь при ошибке sqlcmd. Для локального SQL Server с самоподписанным сертификатом sqlcmd может потребовать `-C`. SQL-скрипты управляют схемой, модели Django имеют `managed = False`.

```powershell
python manage.py check
python manage.py runserver
```

После запуска открой [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Проверки на свежей загрузке

```powershell
sqlcmd -b -S $server -d $env:DB_NAME -U $env:DB_USER -f 65001 -i sql/03_verify.sql
python manage.py shell -c "from warehouse.verify_seed import verify; verify()"
```

SQL-проверка проверяет каскадные обновление и удаление договора, наборное удаление через складской триггер, ограничения, VIEW, процедуру и функции. Изменения при проверке откатываются. Django-проверка сравнивает SQL и ORM задачи 1 по нескольким годам, SQL и Python задачи 3, оба источника общей таблицы, результат процедуры и общий план задачи 2. Загрузчик использует текущий год SQL Server, Django определяет текущий год в часовом поясе приложения.

Формальные выражения РА и РИК приведены в [описании задачи 3](sql/task3.md).
