USE PdM;
GO

DROP TABLE IF EXISTS dbo.source_extract_v1;

SELECT *
INTO dbo.source_extract_v1
FROM dbo.vw_pit_features;

ALTER TABLE dbo.source_extract_v1 ALTER COLUMN machineID       SMALLINT     NOT NULL;
ALTER TABLE dbo.source_extract_v1 ALTER COLUMN prediction_time DATETIME2(0) NOT NULL;
ALTER TABLE dbo.source_extract_v1
    ADD CONSTRAINT PK_source_extract_v1 PRIMARY KEY CLUSTERED (machineID, prediction_time);
GO

DROP TABLE IF EXISTS dbo.feature_lineage;

CREATE TABLE dbo.feature_lineage (
    feature      VARCHAR(60)  NOT NULL PRIMARY KEY,
    source_table VARCHAR(40)  NOT NULL,
    source_cols  VARCHAR(80)  NOT NULL,
    as_of_rule   VARCHAR(60)  NOT NULL,
    definition   VARCHAR(200) NOT NULL
);

INSERT dbo.feature_lineage (feature, source_table, source_cols, as_of_rule, definition) VALUES
('machineID',        'PdM_telemetry', 'machineID', 'key',            'Machine identifier (FK to PdM_machines)'),
('prediction_time',  'PdM_telemetry', 'datetime',  'key',            'Prediction timestamp T (one row per telemetry hour)'),
('model',            'PdM_machines',  'model',     'static',         'Machine model'),
('age',              'PdM_machines',  'age',       'static',         'Machine age as given in the source file'),
('volt',             'PdM_telemetry', 'volt',      'datetime <= T',  'Reading at hour T'),
('rotate',           'PdM_telemetry', 'rotate',    'datetime <= T',  'Reading at hour T'),
('pressure',         'PdM_telemetry', 'pressure',  'datetime <= T',  'Reading at hour T'),
('vibration',        'PdM_telemetry', 'vibration', 'datetime <= T',  'Reading at hour T'),
('n_obs_24h',        'PdM_telemetry', 'datetime',  'datetime <= T',  'Readings in the window T-23h..T (24 when complete)'),
('has_full_window',  'PdM_telemetry', 'datetime',  'datetime <= T',  '1 when n_obs_24h = 24'),
('<sensor>_mean_24h','PdM_telemetry', 'volt|rotate|pressure|vibration', 'datetime <= T', 'Mean over the 24 readings T-23h..T'),
('<sensor>_std_24h', 'PdM_telemetry', 'volt|rotate|pressure|vibration', 'datetime <= T', 'Sample standard deviation over T-23h..T'),
('<sensor>_min_24h', 'PdM_telemetry', 'volt|rotate|pressure|vibration', 'datetime <= T', 'Minimum over T-23h..T'),
('<sensor>_max_24h', 'PdM_telemetry', 'volt|rotate|pressure|vibration', 'datetime <= T', 'Maximum over T-23h..T'),
('<sensor>_lag1h',   'PdM_telemetry', 'volt|rotate|pressure|vibration', 'datetime <= T', 'Reading one hour before T'),
('error<k>_count_24h','PdM_errors',   'errorID',   'datetime < T',   'Count of errorK (k = 1..5) in hours T-24h..T-1h'),
('hours_since_maint_comp<k>','PdM_maint','comp, datetime','datetime < T','Hours from the last maintenance of compK (k = 1..4) before T; NULL if none on record');
GO

SELECT (SELECT COUNT(*) FROM dbo.source_extract_v1) AS extract_rows,
       (SELECT COUNT(*) FROM dbo.PdM_telemetry)     AS telemetry_rows,
       (SELECT COUNT(*) FROM dbo.source_extract_v1 WHERE has_full_window = 1) AS full_window_rows,
       (SELECT COUNT(*) FROM dbo.source_extract_v1 x
        WHERE NOT EXISTS (SELECT 1 FROM dbo.PdM_machines m WHERE m.machineID = x.machineID)) AS orphan_machineIDs,
       (SELECT MIN(prediction_time) FROM dbo.source_extract_v1) AS first_prediction_time,
       (SELECT MAX(prediction_time) FROM dbo.source_extract_v1) AS last_prediction_time;
GO
