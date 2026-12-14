SET NOCOUNT ON;
SET XACT_ABORT ON;
BEGIN TRANSACTION;

CREATE TABLE dbo.Stock (
    id int IDENTITY PRIMARY KEY,
    warehouse_no int NOT NULL CHECK (warehouse_no > 0),
    part_code nvarchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
    unit nvarchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
    quantity int NOT NULL DEFAULT (0) CHECK (quantity >= 0),
    last_operation_date date NOT NULL,
    CONSTRAINT CK_Stock_Codes CHECK (
        part_code <> N'' AND DATALENGTH(part_code) = DATALENGTH(TRIM(part_code))
        AND unit <> N'' AND DATALENGTH(unit) = DATALENGTH(TRIM(unit))
    ),
    CONSTRAINT UQ_Stock_Key UNIQUE (warehouse_no, part_code),
    CONSTRAINT UQ_Stock_ReceiptKey UNIQUE (warehouse_no, part_code, unit)
);

CREATE TABLE dbo.ContractSupply (
    id int IDENTITY PRIMARY KEY,
    contract_no int NOT NULL CHECK (contract_no > 0),
    part_code nvarchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
    unit nvarchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    planned_quantity int NOT NULL CHECK (planned_quantity > 0),
    unit_price decimal(12, 2) NOT NULL CHECK (unit_price >= 0),
    CONSTRAINT CK_Supply_Dates CHECK (end_date >= start_date),
    CONSTRAINT CK_Supply_Codes CHECK (
        part_code <> N'' AND DATALENGTH(part_code) = DATALENGTH(TRIM(part_code))
        AND unit <> N'' AND DATALENGTH(unit) = DATALENGTH(TRIM(unit))
    ),
    CONSTRAINT UQ_Supply_Key UNIQUE (contract_no, part_code),
    CONSTRAINT UQ_Supply_ReceiptKey UNIQUE (contract_no, part_code, unit)
);
CREATE INDEX IX_Supply_Part ON dbo.ContractSupply (part_code, unit);

CREATE TABLE dbo.Receipt (
    id int IDENTITY PRIMARY KEY,
    warehouse_no int NOT NULL,
    document_no int NOT NULL CHECK (document_no > 0),
    contract_no int NOT NULL,
    part_code nvarchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
    unit nvarchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
    quantity int NOT NULL CHECK (quantity > 0),
    receipt_date date NOT NULL,
    CONSTRAINT CK_Receipt_Codes CHECK (
        part_code <> N'' AND DATALENGTH(part_code) = DATALENGTH(TRIM(part_code))
        AND unit <> N'' AND DATALENGTH(unit) = DATALENGTH(TRIM(unit))
    ),
    CONSTRAINT UQ_Receipt_Key UNIQUE (warehouse_no, document_no, contract_no, part_code),
    CONSTRAINT FK_Receipt_Stock FOREIGN KEY (warehouse_no, part_code, unit)
        REFERENCES dbo.Stock (warehouse_no, part_code, unit)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT FK_Receipt_Supply FOREIGN KEY (contract_no, part_code, unit)
        REFERENCES dbo.ContractSupply (contract_no, part_code, unit)
        ON DELETE CASCADE ON UPDATE CASCADE
);
CREATE INDEX IX_Receipt_Stock ON dbo.Receipt (warehouse_no, part_code, unit);
CREATE INDEX IX_Receipt_Supply ON dbo.Receipt (contract_no, part_code, unit) INCLUDE (quantity);
GO

CREATE TRIGGER dbo.TR_Stock_Delete ON dbo.Stock
INSTEAD OF DELETE AS
BEGIN
    SET NOCOUNT ON;
    DELETE r
    FROM dbo.Receipt AS r
    JOIN deleted AS d ON r.warehouse_no = d.warehouse_no
        AND r.part_code = d.part_code AND r.unit = d.unit;

    DELETE s FROM dbo.Stock AS s JOIN deleted AS d ON s.id = d.id;
END;
GO

CREATE TRIGGER dbo.TR_Supply_Unit ON dbo.ContractSupply
AFTER INSERT, UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1
        FROM inserted AS i
        JOIN dbo.ContractSupply AS s WITH (UPDLOCK, HOLDLOCK)
          ON s.part_code = i.part_code
        WHERE s.unit <> i.unit
    )
        THROW 50001, 'A part must use the same unit across contract supplies.', 1;
END;
GO

CREATE VIEW dbo.ReceiptDetails AS
SELECT r.id, r.warehouse_no, r.part_code, s.quantity AS stock_quantity,
       r.document_no, r.receipt_date, r.quantity AS receipt_quantity,
       r.contract_no, c.planned_quantity, c.end_date
FROM dbo.Receipt AS r
JOIN dbo.Stock AS s ON r.warehouse_no = s.warehouse_no
    AND r.part_code = s.part_code AND r.unit = s.unit
JOIN dbo.ContractSupply AS c ON r.contract_no = c.contract_no
    AND r.part_code = c.part_code AND r.unit = c.unit;
GO

CREATE PROCEDURE dbo.CountReceiptsByYear
    @year int,
    @receipt_count bigint OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    IF @year IS NULL OR @year NOT BETWEEN 1 AND 9999
        THROW 50002, 'Invalid year.', 1;

    SELECT @receipt_count = COUNT_BIG(*)
    FROM dbo.Receipt WHERE YEAR(receipt_date) = @year;
END;
GO

CREATE FUNCTION dbo.TotalStock (@part_code nvarchar(32))
RETURNS bigint
AS
BEGIN
    RETURN (
        SELECT COALESCE(SUM(CONVERT(bigint, quantity)), 0)
        FROM dbo.Stock WHERE part_code = @part_code
    );
END;
GO

CREATE FUNCTION dbo.StockByWarehouse (@warehouse_no int)
RETURNS TABLE
AS RETURN (
    SELECT id, warehouse_no, part_code, unit, quantity, last_operation_date
    FROM dbo.Stock WHERE warehouse_no = @warehouse_no
);
GO
COMMIT;
