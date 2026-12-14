SET NOCOUNT ON;
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @year int = YEAR(GETDATE());
DECLARE @start date = DATEFROMPARTS(@year, 1, 1);
DECLARE @end date = DATEFROMPARTS(@year, 10, 1);
DECLARE @next date = DATEFROMPARTS(@year + 1, 10, 1);
DECLARE @previous date = DATEFROMPARTS(@year - 1, 10, 1);

INSERT dbo.Stock (warehouse_no, part_code, unit, quantity, last_operation_date) VALUES
(1, N'A', N'шт', 200, @start), (2, N'A', N'шт', 300, @start),
(1, N'B', N'шт', 100, @start), (1, N'C', N'шт', 400, @start),
(1, N'D', N'шт', 500, @start), (2, N'D', N'шт', 40, @start),
(1, N'E', N'шт', 600, @start), (1, N'F', N'шт', 700, @start);

INSERT dbo.ContractSupply (contract_no, part_code, unit, start_date, end_date, planned_quantity, unit_price) VALUES
(101, N'A', N'шт', @start, @end, 1001, 1),
(102, N'B', N'шт', @start, @end, 1000, 1),
(103, N'C', N'шт', @start, @end, 1200, 1),
(104, N'D', N'шт', @start, @end, 1300, 1),
(105, N'E', N'шт', @start, @end, 1400, 1),
(106, N'A', N'шт', @start, @end, 500, 1),
(107, N'A', N'шт', @start, @next, 300, 1),
(108, N'A', N'шт', @previous, @previous, 200, 1);

INSERT dbo.Receipt (warehouse_no, document_no, contract_no, part_code, unit, quantity, receipt_date) VALUES
(1, 1, 101, N'A', N'шт', 51, @start),
(2, 1, 101, N'A', N'шт', 70, @start),
(1, 2, 102, N'B', N'шт', 75, @start),
(1, 3, 104, N'D', N'шт', 50, @start),
(2, 3, 104, N'D', N'шт', 90, @start),
(1, 4, 105, N'E', N'шт', 49, @start),
(1, 5, 107, N'A', N'шт', 60, @start),
(1, 6, 108, N'A', N'шт', 70, @previous);
COMMIT;
