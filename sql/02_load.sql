USE PdM;
GO

DECLARE @path NVARCHAR(4000) = CONVERT(NVARCHAR(4000), SESSION_CONTEXT(N'PdMRawDir'));
IF NULLIF(LTRIM(RTRIM(@path)), N'') IS NULL
    THROW 50001, 'Set PdMRawDir to the server-side raw CSV directory before loading.', 1;
IF RIGHT(@path, 1) NOT IN (N'/', N'\')
    SET @path += CASE WHEN CHARINDEX(N'\', @path) > 0 THEN N'\' ELSE N'/' END;
DECLARE @sql  NVARCHAR(MAX);

DECLARE @t TABLE (tbl SYSNAME);
INSERT @t VALUES ('PdM_machines'),('PdM_errors'),('PdM_maint'),('PdM_failures'),('PdM_telemetry');

DECLARE @name SYSNAME;
DECLARE c CURSOR LOCAL FAST_FORWARD FOR SELECT tbl FROM @t;
OPEN c; FETCH NEXT FROM c INTO @name;
WHILE @@FETCH_STATUS = 0
BEGIN
    SET @sql = N'TRUNCATE TABLE dbo.' + QUOTENAME(@name) + N';
                 BULK INSERT dbo.' + QUOTENAME(@name) + N'
                 FROM ''' + REPLACE(@path, N'''', N'''''') + @name + N'.csv''
                 WITH (FORMAT = ''CSV'', FIRSTROW = 2, FIELDTERMINATOR = '','', TABLOCK);';
    EXEC sp_executesql @sql;
    FETCH NEXT FROM c INTO @name;
END
CLOSE c; DEALLOCATE c;
GO

/* Reconciliation against the row counts of the original CSVs */
SELECT x.tbl, x.expected_rows, x.actual_rows,
       CASE WHEN x.expected_rows = x.actual_rows THEN 'OK' ELSE 'MISMATCH' END AS status
FROM (
    SELECT 'PdM_machines'  AS tbl,    100 AS expected_rows, (SELECT COUNT(*) FROM dbo.PdM_machines)  AS actual_rows UNION ALL
    SELECT 'PdM_telemetry',        876100,                  (SELECT COUNT(*) FROM dbo.PdM_telemetry)               UNION ALL
    SELECT 'PdM_errors',             3919,                  (SELECT COUNT(*) FROM dbo.PdM_errors)                  UNION ALL
    SELECT 'PdM_maint',              3286,                  (SELECT COUNT(*) FROM dbo.PdM_maint)                   UNION ALL
    SELECT 'PdM_failures',            761,                  (SELECT COUNT(*) FROM dbo.PdM_failures)
) x;
GO
