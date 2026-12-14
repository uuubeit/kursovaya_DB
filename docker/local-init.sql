BEGIN TRANSACTION;
GO
:r /app/sql/01_schema.sql
GO
:r /app/sql/02_seed.sql
GO
COMMIT;
GO
