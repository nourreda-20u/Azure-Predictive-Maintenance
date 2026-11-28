USE PdM;
GO

IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_PdM_machines')
    ALTER TABLE dbo.PdM_machines
        ADD CONSTRAINT PK_PdM_machines PRIMARY KEY CLUSTERED (machineID);

IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_PdM_telemetry')
    ALTER TABLE dbo.PdM_telemetry
        ADD CONSTRAINT PK_PdM_telemetry PRIMARY KEY CLUSTERED (machineID, [datetime]);

IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_PdM_errors')
    ALTER TABLE dbo.PdM_errors
        ADD CONSTRAINT PK_PdM_errors PRIMARY KEY CLUSTERED (machineID, [datetime], errorID);

IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_PdM_maint')
    ALTER TABLE dbo.PdM_maint
        ADD CONSTRAINT PK_PdM_maint PRIMARY KEY CLUSTERED (machineID, [datetime], comp);

IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_PdM_failures')
    ALTER TABLE dbo.PdM_failures
        ADD CONSTRAINT PK_PdM_failures PRIMARY KEY CLUSTERED (machineID, [datetime], failure);
GO

IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_PdM_telemetry_machines')
    ALTER TABLE dbo.PdM_telemetry
        ADD CONSTRAINT FK_PdM_telemetry_machines FOREIGN KEY (machineID) REFERENCES dbo.PdM_machines (machineID);

IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_PdM_errors_machines')
    ALTER TABLE dbo.PdM_errors
        ADD CONSTRAINT FK_PdM_errors_machines FOREIGN KEY (machineID) REFERENCES dbo.PdM_machines (machineID);

IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_PdM_maint_machines')
    ALTER TABLE dbo.PdM_maint
        ADD CONSTRAINT FK_PdM_maint_machines FOREIGN KEY (machineID) REFERENCES dbo.PdM_machines (machineID);

IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_PdM_failures_machines')
    ALTER TABLE dbo.PdM_failures
        ADD CONSTRAINT FK_PdM_failures_machines FOREIGN KEY (machineID) REFERENCES dbo.PdM_machines (machineID);
GO

SELECT OBJECT_NAME(parent_object_id) AS tbl, name AS constraint_name, 'PRIMARY KEY' AS kind
FROM sys.key_constraints WHERE type = 'PK'
UNION ALL
SELECT OBJECT_NAME(parent_object_id), name, 'FOREIGN KEY'
FROM sys.foreign_keys
ORDER BY kind DESC, tbl;
GO
