IF DB_ID('PdM') IS NULL CREATE DATABASE PdM;
GO
USE PdM;
GO

DROP TABLE IF EXISTS dbo.PdM_telemetry;
DROP TABLE IF EXISTS dbo.PdM_errors;
DROP TABLE IF EXISTS dbo.PdM_maint;
DROP TABLE IF EXISTS dbo.PdM_failures;
DROP TABLE IF EXISTS dbo.PdM_machines;
GO

CREATE TABLE dbo.PdM_machines (
    machineID SMALLINT    NOT NULL,
    model     VARCHAR(10) NOT NULL,
    age       SMALLINT    NOT NULL
);

CREATE TABLE dbo.PdM_telemetry (
    [datetime] DATETIME2(0) NOT NULL,
    machineID  SMALLINT     NOT NULL,
    volt       FLOAT        NOT NULL,
    rotate     FLOAT        NOT NULL,
    pressure   FLOAT        NOT NULL,
    vibration  FLOAT        NOT NULL
);

CREATE TABLE dbo.PdM_errors (
    [datetime] DATETIME2(0) NOT NULL,
    machineID  SMALLINT     NOT NULL,
    errorID    VARCHAR(10)  NOT NULL
);

CREATE TABLE dbo.PdM_maint (
    [datetime] DATETIME2(0) NOT NULL,
    machineID  SMALLINT     NOT NULL,
    comp       VARCHAR(10)  NOT NULL
);

CREATE TABLE dbo.PdM_failures (
    [datetime] DATETIME2(0) NOT NULL,
    machineID  SMALLINT     NOT NULL,
    failure    VARCHAR(10)  NOT NULL
);
GO
