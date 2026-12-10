USE PdM;
GO

CREATE OR ALTER VIEW dbo.vw_pit_features AS
WITH err_hourly AS (
    SELECT machineID, [datetime],
           SUM(CASE WHEN errorID = 'error1' THEN 1 ELSE 0 END) AS e1,
           SUM(CASE WHEN errorID = 'error2' THEN 1 ELSE 0 END) AS e2,
           SUM(CASE WHEN errorID = 'error3' THEN 1 ELSE 0 END) AS e3,
           SUM(CASE WHEN errorID = 'error4' THEN 1 ELSE 0 END) AS e4,
           SUM(CASE WHEN errorID = 'error5' THEN 1 ELSE 0 END) AS e5
    FROM dbo.PdM_errors
    GROUP BY machineID, [datetime]
),
base AS (
    SELECT t.machineID, t.[datetime] AS prediction_time,
           t.volt, t.rotate, t.pressure, t.vibration,
           ISNULL(h.e1, 0) AS e1, ISNULL(h.e2, 0) AS e2, ISNULL(h.e3, 0) AS e3,
           ISNULL(h.e4, 0) AS e4, ISNULL(h.e5, 0) AS e5
    FROM dbo.PdM_telemetry t
    LEFT JOIN err_hourly h
           ON h.machineID = t.machineID AND h.[datetime] = t.[datetime]
),
roll AS (
    SELECT machineID, prediction_time,
           volt, rotate, pressure, vibration,
           COUNT(*) OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS n_obs_24h,

           AVG(volt)      OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS volt_mean_24h,
           STDEV(volt)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS volt_std_24h,
           MIN(volt)      OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS volt_min_24h,
           MAX(volt)      OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS volt_max_24h,
           LAG(volt, 1)   OVER (PARTITION BY machineID ORDER BY prediction_time) AS volt_lag1h,

           AVG(rotate)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS rotate_mean_24h,
           STDEV(rotate)  OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS rotate_std_24h,
           MIN(rotate)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS rotate_min_24h,
           MAX(rotate)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS rotate_max_24h,
           LAG(rotate, 1) OVER (PARTITION BY machineID ORDER BY prediction_time) AS rotate_lag1h,

           AVG(pressure)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS pressure_mean_24h,
           STDEV(pressure)  OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS pressure_std_24h,
           MIN(pressure)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS pressure_min_24h,
           MAX(pressure)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS pressure_max_24h,
           LAG(pressure, 1) OVER (PARTITION BY machineID ORDER BY prediction_time) AS pressure_lag1h,

           AVG(vibration)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS vibration_mean_24h,
           STDEV(vibration)  OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS vibration_std_24h,
           MIN(vibration)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS vibration_min_24h,
           MAX(vibration)    OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS vibration_max_24h,
           LAG(vibration, 1) OVER (PARTITION BY machineID ORDER BY prediction_time) AS vibration_lag1h,

           ISNULL(SUM(e1) OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING), 0) AS error1_count_24h,
           ISNULL(SUM(e2) OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING), 0) AS error2_count_24h,
           ISNULL(SUM(e3) OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING), 0) AS error3_count_24h,
           ISNULL(SUM(e4) OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING), 0) AS error4_count_24h,
           ISNULL(SUM(e5) OVER (PARTITION BY machineID ORDER BY prediction_time ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING), 0) AS error5_count_24h
    FROM base
)
SELECT r.machineID,
       r.prediction_time,
       m.model,
       m.age,
       r.volt, r.rotate, r.pressure, r.vibration,
       r.n_obs_24h,
       CASE WHEN r.n_obs_24h = 24 THEN 1 ELSE 0 END AS has_full_window,
       r.volt_mean_24h,      r.volt_std_24h,      r.volt_min_24h,      r.volt_max_24h,      r.volt_lag1h,
       r.rotate_mean_24h,    r.rotate_std_24h,    r.rotate_min_24h,    r.rotate_max_24h,    r.rotate_lag1h,
       r.pressure_mean_24h,  r.pressure_std_24h,  r.pressure_min_24h,  r.pressure_max_24h,  r.pressure_lag1h,
       r.vibration_mean_24h, r.vibration_std_24h, r.vibration_min_24h, r.vibration_max_24h, r.vibration_lag1h,
       r.error1_count_24h, r.error2_count_24h, r.error3_count_24h, r.error4_count_24h, r.error5_count_24h,
       DATEDIFF(HOUR, m1.last_dt, r.prediction_time) AS hours_since_maint_comp1,
       DATEDIFF(HOUR, m2.last_dt, r.prediction_time) AS hours_since_maint_comp2,
       DATEDIFF(HOUR, m3.last_dt, r.prediction_time) AS hours_since_maint_comp3,
       DATEDIFF(HOUR, m4.last_dt, r.prediction_time) AS hours_since_maint_comp4
FROM roll r
JOIN dbo.PdM_machines m ON m.machineID = r.machineID
OUTER APPLY (SELECT TOP (1) mt.[datetime] AS last_dt FROM dbo.PdM_maint mt
             WHERE mt.machineID = r.machineID AND mt.comp = 'comp1' AND mt.[datetime] < r.prediction_time
             ORDER BY mt.[datetime] DESC) m1
OUTER APPLY (SELECT TOP (1) mt.[datetime] AS last_dt FROM dbo.PdM_maint mt
             WHERE mt.machineID = r.machineID AND mt.comp = 'comp2' AND mt.[datetime] < r.prediction_time
             ORDER BY mt.[datetime] DESC) m2
OUTER APPLY (SELECT TOP (1) mt.[datetime] AS last_dt FROM dbo.PdM_maint mt
             WHERE mt.machineID = r.machineID AND mt.comp = 'comp3' AND mt.[datetime] < r.prediction_time
             ORDER BY mt.[datetime] DESC) m3
OUTER APPLY (SELECT TOP (1) mt.[datetime] AS last_dt FROM dbo.PdM_maint mt
             WHERE mt.machineID = r.machineID AND mt.comp = 'comp4' AND mt.[datetime] < r.prediction_time
             ORDER BY mt.[datetime] DESC) m4;
GO

SELECT (SELECT COUNT(*) FROM dbo.vw_pit_features) AS view_rows,
       (SELECT COUNT(*) FROM dbo.PdM_telemetry)   AS telemetry_rows,
       (SELECT COUNT(*) FROM (SELECT machineID, prediction_time
                              FROM dbo.vw_pit_features
                              GROUP BY machineID, prediction_time HAVING COUNT(*) > 1) d) AS duplicated_keys;
GO

WITH v AS (
    SELECT * FROM dbo.vw_pit_features WHERE machineID <= 3 AND has_full_window = 1
)
SELECT COUNT(*) AS rows_checked,
       SUM(CASE WHEN ABS(v.volt_mean_24h - s.volt_avg) > 1e-6
                  OR ABS(v.vibration_max_24h - s.vib_max) > 1e-9
                  OR v.error1_count_24h <> y.e1 OR v.error2_count_24h <> y.e2
                  OR v.error3_count_24h <> y.e3 OR v.error4_count_24h <> y.e4
                  OR v.error5_count_24h <> y.e5
                  OR ISNULL(v.hours_since_maint_comp1, -1) <> ISNULL(DATEDIFF(HOUR, z.c1, v.prediction_time), -1)
                  OR ISNULL(v.hours_since_maint_comp2, -1) <> ISNULL(DATEDIFF(HOUR, z.c2, v.prediction_time), -1)
                  OR ISNULL(v.hours_since_maint_comp3, -1) <> ISNULL(DATEDIFF(HOUR, z.c3, v.prediction_time), -1)
                  OR ISNULL(v.hours_since_maint_comp4, -1) <> ISNULL(DATEDIFF(HOUR, z.c4, v.prediction_time), -1)
                THEN 1 ELSE 0 END) AS mismatches
FROM v
CROSS APPLY (SELECT AVG(t.volt) AS volt_avg, MAX(t.vibration) AS vib_max
             FROM dbo.PdM_telemetry t
             WHERE t.machineID = v.machineID
               AND t.[datetime] >  DATEADD(HOUR, -24, v.prediction_time)
               AND t.[datetime] <= v.prediction_time) s
CROSS APPLY (SELECT COUNT(CASE WHEN e.errorID = 'error1' THEN 1 END) AS e1,
                    COUNT(CASE WHEN e.errorID = 'error2' THEN 1 END) AS e2,
                    COUNT(CASE WHEN e.errorID = 'error3' THEN 1 END) AS e3,
                    COUNT(CASE WHEN e.errorID = 'error4' THEN 1 END) AS e4,
                    COUNT(CASE WHEN e.errorID = 'error5' THEN 1 END) AS e5
             FROM dbo.PdM_errors e
             WHERE e.machineID = v.machineID
               AND e.[datetime] >= DATEADD(HOUR, -24, v.prediction_time)
               AND e.[datetime] <  v.prediction_time) y
CROSS APPLY (SELECT MAX(CASE WHEN mt.comp = 'comp1' THEN mt.[datetime] END) AS c1,
                    MAX(CASE WHEN mt.comp = 'comp2' THEN mt.[datetime] END) AS c2,
                    MAX(CASE WHEN mt.comp = 'comp3' THEN mt.[datetime] END) AS c3,
                    MAX(CASE WHEN mt.comp = 'comp4' THEN mt.[datetime] END) AS c4
             FROM dbo.PdM_maint mt
             WHERE mt.machineID = v.machineID AND mt.[datetime] < v.prediction_time) z;
GO


DECLARE @machineID SMALLINT     = 1;
DECLARE @cutoff    DATETIME2(0) = '2015-06-01 12:00:00';


SELECT * FROM dbo.vw_pit_features WHERE machineID = @machineID AND prediction_time = @cutoff;


SELECT [datetime], volt, rotate, pressure, vibration
FROM dbo.PdM_telemetry
WHERE machineID = @machineID
  AND [datetime] >  DATEADD(HOUR, -24, @cutoff) AND [datetime] <= @cutoff
ORDER BY [datetime];

SELECT [datetime], errorID
FROM dbo.PdM_errors
WHERE machineID = @machineID
  AND [datetime] >= DATEADD(HOUR, -24, @cutoff) AND [datetime] < @cutoff
ORDER BY [datetime];


SELECT comp, MAX([datetime]) AS last_maintenance
FROM dbo.PdM_maint
WHERE machineID = @machineID AND [datetime] < @cutoff
GROUP BY comp
ORDER BY comp;
GO
