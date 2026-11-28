USE PdM;
GO

SELECT check_name, issue_count, expected,
       CASE WHEN issue_count = expected THEN 'PASS' ELSE 'REVIEW' END AS status
FROM (
    SELECT '01 machines: duplicate machineID' AS check_name,
           (SELECT COUNT(*) FROM (SELECT machineID FROM dbo.PdM_machines GROUP BY machineID HAVING COUNT(*) > 1) x) AS issue_count, 0 AS expected
    UNION ALL SELECT '02 telemetry: duplicate (machineID, datetime) keys',
           (SELECT COUNT(*) FROM (SELECT machineID, [datetime] FROM dbo.PdM_telemetry GROUP BY machineID, [datetime] HAVING COUNT(*) > 1) x), 0
    UNION ALL SELECT '03 telemetry: missing hours (expected grid minus actual rows)',
           (SELECT ISNULL(SUM(DATEDIFF(HOUR, mn, mx) + 1 - cnt), 0)
            FROM (SELECT machineID, MIN([datetime]) mn, MAX([datetime]) mx, COUNT(*) cnt
                  FROM dbo.PdM_telemetry GROUP BY machineID) g), 0
    UNION ALL SELECT '04 telemetry: timestamps not on the exact hour',
           (SELECT COUNT(*) FROM dbo.PdM_telemetry WHERE DATEPART(MINUTE, [datetime]) <> 0 OR DATEPART(SECOND, [datetime]) <> 0), 0
    UNION ALL SELECT '05 telemetry: orphan machineID',
           (SELECT COUNT(*) FROM dbo.PdM_telemetry t WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_machines m WHERE m.machineID = t.machineID)), 0
    UNION ALL SELECT '06 errors: orphan machineID',
           (SELECT COUNT(*) FROM dbo.PdM_errors t WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_machines m WHERE m.machineID = t.machineID)), 0
    UNION ALL SELECT '07 maint: orphan machineID',
           (SELECT COUNT(*) FROM dbo.PdM_maint t WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_machines m WHERE m.machineID = t.machineID)), 0
    UNION ALL SELECT '08 failures: orphan machineID',
           (SELECT COUNT(*) FROM dbo.PdM_failures t WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_machines m WHERE m.machineID = t.machineID)), 0
    UNION ALL SELECT '09 machines with no telemetry',
           (SELECT COUNT(*) FROM dbo.PdM_machines m WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_telemetry t WHERE t.machineID = m.machineID)), 0
    UNION ALL SELECT '10 telemetry: sensor values <= 0',
           (SELECT COUNT(*) FROM dbo.PdM_telemetry WHERE volt <= 0 OR rotate <= 0 OR pressure <= 0 OR vibration <= 0), 0
    UNION ALL SELECT '11 errors: events not on the telemetry hourly grid',
           (SELECT COUNT(*) FROM dbo.PdM_errors e WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_telemetry t WHERE t.machineID = e.machineID AND t.[datetime] = e.[datetime])), 0
    UNION ALL SELECT '12 failures: events not on the telemetry hourly grid',
           (SELECT COUNT(*) FROM dbo.PdM_failures f WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_telemetry t WHERE t.machineID = f.machineID AND t.[datetime] = f.[datetime])), 0
    UNION ALL SELECT '13 errors: fully duplicated rows',
           (SELECT COUNT(*) FROM (SELECT [datetime], machineID, errorID FROM dbo.PdM_errors GROUP BY [datetime], machineID, errorID HAVING COUNT(*) > 1) x), 0
    UNION ALL SELECT '14 maint: fully duplicated rows',
           (SELECT COUNT(*) FROM (SELECT [datetime], machineID, comp FROM dbo.PdM_maint GROUP BY [datetime], machineID, comp HAVING COUNT(*) > 1) x), 0
    UNION ALL SELECT '15 failures: fully duplicated rows',
           (SELECT COUNT(*) FROM (SELECT [datetime], machineID, failure FROM dbo.PdM_failures GROUP BY [datetime], machineID, failure HAVING COUNT(*) > 1) x), 0
) r
ORDER BY check_name;

SELECT 'PdM_errors' AS tbl, COUNT(*) AS total_rows,
       COUNT(DISTINCT CONCAT(machineID, '|', [datetime])) AS distinct_machine_hour,
       COUNT(*) - COUNT(DISTINCT CONCAT(machineID, '|', [datetime])) AS rows_sharing_machine_hour,
       COUNT(DISTINCT CONCAT(machineID, '|', [datetime], '|', errorID)) AS unique_with_type
FROM dbo.PdM_errors
UNION ALL
SELECT 'PdM_maint', COUNT(*),
       COUNT(DISTINCT CONCAT(machineID, '|', [datetime])),
       COUNT(*) - COUNT(DISTINCT CONCAT(machineID, '|', [datetime])),
       COUNT(DISTINCT CONCAT(machineID, '|', [datetime], '|', comp))
FROM dbo.PdM_maint
UNION ALL
SELECT 'PdM_failures', COUNT(*),
       COUNT(DISTINCT CONCAT(machineID, '|', [datetime])),
       COUNT(*) - COUNT(DISTINCT CONCAT(machineID, '|', [datetime])),
       COUNT(DISTINCT CONCAT(machineID, '|', [datetime], '|', failure))
FROM dbo.PdM_failures;

SELECT 'telemetry' AS tbl, COUNT(DISTINCT machineID) AS machines, MIN([datetime]) AS first_ts, MAX([datetime]) AS last_ts FROM dbo.PdM_telemetry
UNION ALL SELECT 'errors',   COUNT(DISTINCT machineID), MIN([datetime]), MAX([datetime]) FROM dbo.PdM_errors
UNION ALL SELECT 'maint',    COUNT(DISTINCT machineID), MIN([datetime]), MAX([datetime]) FROM dbo.PdM_maint
UNION ALL SELECT 'failures', COUNT(DISTINCT machineID), MIN([datetime]), MAX([datetime]) FROM dbo.PdM_failures;
GO
