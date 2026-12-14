SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @year int = YEAR(GETDATE());
DECLARE @count bigint;
EXEC dbo.CountReceiptsByYear @year = @year, @receipt_count = @count OUTPUT;
IF @count IS NULL OR @count <> 7 THROW 51000, 'Unexpected procedure count.', 1;
IF dbo.TotalStock(N'A') <> 500 THROW 51000, 'Unexpected scalar function result.', 1;
IF (SELECT COUNT(*) FROM dbo.StockByWarehouse(2)) <> 2
    THROW 51000, 'Unexpected table function result.', 1;
IF (SELECT COUNT(*) FROM dbo.ReceiptDetails) <> 8
    THROW 51000, 'Unexpected view size.', 1;

BEGIN TRY
    BEGIN TRANSACTION;

    UPDATE dbo.ContractSupply SET contract_no = 901 WHERE contract_no = 101;
    IF EXISTS (SELECT 1 FROM dbo.Receipt WHERE contract_no = 101)
        OR (SELECT COUNT(*) FROM dbo.Receipt WHERE contract_no = 901) <> 2
        THROW 51000, 'ON UPDATE CASCADE failed.', 1;

    DELETE dbo.ContractSupply WHERE contract_no IN (901, 102);
    IF EXISTS (SELECT 1 FROM dbo.Receipt WHERE contract_no IN (901, 102))
        OR (SELECT COUNT(*) FROM dbo.Receipt) <> 5
        THROW 51000, 'ON DELETE CASCADE failed.', 1;

    DELETE dbo.Stock WHERE part_code IN (N'D', N'E');
    IF EXISTS (SELECT 1 FROM dbo.Receipt WHERE part_code IN (N'D', N'E'))
        OR EXISTS (SELECT 1 FROM dbo.Stock WHERE part_code IN (N'D', N'E'))
        OR (SELECT COUNT(*) FROM dbo.Receipt) <> 2
        THROW 51000, 'Stock delete trigger failed.', 1;

    ROLLBACK TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

BEGIN TRY
    BEGIN TRANSACTION;
    -- Both rows have the same part with different units in one statement.
    INSERT dbo.ContractSupply (contract_no, part_code, unit, start_date, end_date, planned_quantity, unit_price)
    VALUES (991, N'UNIT_TEST', N'kg', '20000101', '20000101', 1, 0),
           (992, N'UNIT_TEST', N'g', '20000101', '20000101', 1, 0);
    ROLLBACK TRANSACTION;
    THROW 51000, 'Supply unit trigger failed.', 1;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    IF ERROR_NUMBER() <> 50001 THROW;
END CATCH;

BEGIN TRY
    BEGIN TRANSACTION;
    UPDATE dbo.Stock SET warehouse_no = 3 WHERE warehouse_no = 1 AND part_code = N'A';
    ROLLBACK TRANSACTION;
    THROW 51000, 'Stock foreign key accepted an incompatible key update.', 1;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    IF ERROR_NUMBER() <> 547 THROW;
END CATCH;

BEGIN TRY
    BEGIN TRANSACTION;
    UPDATE dbo.Receipt SET quantity = 0 WHERE contract_no = 101;
    ROLLBACK TRANSACTION;
    THROW 51000, 'Receipt constraint accepted zero quantity.', 1;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    IF ERROR_NUMBER() <> 547 THROW;
END CATCH;

PRINT 'Procedure, functions, view, constraints, cascades and unit trigger passed.';
