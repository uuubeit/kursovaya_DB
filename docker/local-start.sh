set -eu

export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"
export DB_NAME=Kursach
export DB_HOST=127.0.0.1
export DB_USER=sa
export DB_PASSWORD="$MSSQL_SA_PASSWORD"
export DB_EXTRA_PARAMS='TrustServerCertificate=yes'
export DJANGO_DEBUG=1
export PYTHONPATH=/app/.venv/linux
export PYTHONDONTWRITEBYTECODE=1

/opt/mssql/bin/sqlservr &
sql_pid=$!
django_pid=
cleanup() {
    if [ -n "$django_pid" ]; then kill "$django_pid" 2>/dev/null || true; fi
    kill "$sql_pid" 2>/dev/null || true
    wait || true
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT

sql() {
    /opt/mssql-tools18/bin/sqlcmd -S tcp:127.0.0.1,1433 -U sa -C -b -l 2 "$@"
}

ready=0
for attempt in $(seq 1 45); do
    if sql -Q 'SET NOCOUNT ON; SELECT 1;' >/dev/null 2>&1; then
        ready=1
        break
    fi
    kill -0 "$sql_pid"
    sleep 2
done
if [ "$ready" -eq 0 ]; then
    echo 'SQL Server did not become ready.' >&2
    exit 1
fi

sql -Q "IF DB_ID(N'Kursach') IS NULL CREATE DATABASE Kursach;"
if [ "$(sql -h -1 -W -d "$DB_NAME" -Q "SET NOCOUNT ON; SELECT IIF(OBJECT_ID(N'dbo.Stock', N'U') IS NULL, 0, 1);" | tr -d '[:space:]')" = 0 ]; then
    sql -d "$DB_NAME" -i /app/docker/local-init.sql
fi

python3 manage.py runserver 0.0.0.0:8000 --noreload &
django_pid=$!
wait -n "$sql_pid" "$django_pid"
