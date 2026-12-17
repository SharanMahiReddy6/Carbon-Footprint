-- ============================================================================
-- Carbon Footprint and ESG Reporting Tracker - Schema Creation (T-SQL)
-- Database: CarbonFootprintDB (Microsoft SQL Server)
-- Normalised to 3NF with 7 tables including the InitiativeFacility junction
-- ============================================================================

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'CarbonFootprintDB')
BEGIN
    CREATE DATABASE [CarbonFootprintDB];
END
GO

USE [CarbonFootprintDB];
GO

-- Drop views and tables in dependency order if re-running cleanly
IF OBJECT_ID(N'dbo.vw_VerifiedEmissionsSummary', N'V') IS NOT NULL
    DROP VIEW dbo.vw_VerifiedEmissionsSummary;
GO

IF OBJECT_ID(N'dbo.InitiativeFacility', N'U') IS NOT NULL DROP TABLE dbo.InitiativeFacility;
IF OBJECT_ID(N'dbo.Initiative', N'U') IS NOT NULL DROP TABLE dbo.Initiative;
IF OBJECT_ID(N'dbo.ReductionTarget', N'U') IS NOT NULL DROP TABLE dbo.ReductionTarget;
IF OBJECT_ID(N'dbo.ActivityRecord', N'U') IS NOT NULL DROP TABLE dbo.ActivityRecord;
IF OBJECT_ID(N'dbo.EmissionFactor', N'U') IS NOT NULL DROP TABLE dbo.EmissionFactor;
IF OBJECT_ID(N'dbo.ActivityType', N'U') IS NOT NULL DROP TABLE dbo.ActivityType;
IF OBJECT_ID(N'dbo.Facility', N'U') IS NOT NULL DROP TABLE dbo.Facility;
GO

-- 1. Facility
CREATE TABLE dbo.Facility (
    FacilityID      INT IDENTITY(1,1) NOT NULL,
    FacilityName    VARCHAR(100) NOT NULL,
    Location        VARCHAR(120) NOT NULL,
    FacilityType    VARCHAR(50) NOT NULL,
    CreatedAt       DATETIME2 NOT NULL CONSTRAINT DF_Facility_CreatedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_Facility PRIMARY KEY CLUSTERED (FacilityID),
    CONSTRAINT UQ_Facility_Name UNIQUE (FacilityName)
);
GO

-- 2. ActivityType
CREATE TABLE dbo.ActivityType (
    ActivityTypeID  INT IDENTITY(1,1) NOT NULL,
    TypeName        VARCHAR(100) NOT NULL,
    Unit            VARCHAR(30) NOT NULL,
    Scope           VARCHAR(20) NOT NULL,
    Description     VARCHAR(255) NULL,
    CONSTRAINT PK_ActivityType PRIMARY KEY CLUSTERED (ActivityTypeID),
    CONSTRAINT UQ_ActivityType_Name UNIQUE (TypeName),
    CONSTRAINT CK_ActivityType_Scope CHECK (Scope IN ('Scope 1', 'Scope 2', 'Scope 3'))
);
GO

-- 3. EmissionFactor (one factor per ActivityType per Year)
CREATE TABLE dbo.EmissionFactor (
    FactorID        INT IDENTITY(1,1) NOT NULL,
    ActivityTypeID  INT NOT NULL,
    ApplicableYear  INT NOT NULL,
    FactorValue     DECIMAL(12, 6) NOT NULL,
    Source          VARCHAR(100) NOT NULL,
    CONSTRAINT PK_EmissionFactor PRIMARY KEY CLUSTERED (FactorID),
    CONSTRAINT FK_EmissionFactor_ActivityType FOREIGN KEY (ActivityTypeID)
        REFERENCES dbo.ActivityType (ActivityTypeID),
    CONSTRAINT UQ_EmissionFactor_Type_Year UNIQUE (ActivityTypeID, ApplicableYear),
    CONSTRAINT CK_EmissionFactor_Positive CHECK (FactorValue > 0),
    CONSTRAINT CK_EmissionFactor_Year CHECK (ApplicableYear BETWEEN 1990 AND 2100)
);
GO

-- 4. ActivityRecord (main transaction table)
CREATE TABLE dbo.ActivityRecord (
    RecordID        INT IDENTITY(1,1) NOT NULL,
    FacilityID      INT NOT NULL,
    ActivityTypeID  INT NOT NULL,
    FactorID        INT NOT NULL,
    ActivityDate    DATE NOT NULL,
    ActivityYear    INT NOT NULL,
    Quantity        DECIMAL(14, 4) NOT NULL,
    CO2eAmount      DECIMAL(18, 4) NOT NULL,
    Status          VARCHAR(20) NOT NULL CONSTRAINT DF_ActivityRecord_Status DEFAULT 'Draft',
    EnteredBy       VARCHAR(100) NOT NULL,
    VerifiedBy      VARCHAR(100) NULL,
    VerifiedAt      DATETIME2 NULL,
    Notes           VARCHAR(255) NULL,
    CreatedAt       DATETIME2 NOT NULL CONSTRAINT DF_ActivityRecord_CreatedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_ActivityRecord PRIMARY KEY CLUSTERED (RecordID),
    CONSTRAINT FK_ActivityRecord_Facility FOREIGN KEY (FacilityID)
        REFERENCES dbo.Facility (FacilityID),
    CONSTRAINT FK_ActivityRecord_ActivityType FOREIGN KEY (ActivityTypeID)
        REFERENCES dbo.ActivityType (ActivityTypeID),
    CONSTRAINT FK_ActivityRecord_EmissionFactor FOREIGN KEY (FactorID)
        REFERENCES dbo.EmissionFactor (FactorID),
    CONSTRAINT CK_ActivityRecord_Quantity CHECK (Quantity > 0),
    CONSTRAINT CK_ActivityRecord_CO2e CHECK (CO2eAmount >= 0),
    CONSTRAINT CK_ActivityRecord_Status CHECK (Status IN ('Draft', 'Submitted', 'Verified')),
    CONSTRAINT CK_ActivityRecord_NoSelfVerify CHECK (
        VerifiedBy IS NULL OR LOWER(LTRIM(RTRIM(VerifiedBy))) <> LOWER(LTRIM(RTRIM(EnteredBy)))
    )
);
GO

-- 5. ReductionTarget
CREATE TABLE dbo.ReductionTarget (
    TargetID            INT IDENTITY(1,1) NOT NULL,
    FacilityID          INT NOT NULL,
    TargetName          VARCHAR(120) NOT NULL,
    BaselineYear        INT NOT NULL,
    TargetYear          INT NOT NULL,
    BaselineCO2e        DECIMAL(18, 4) NOT NULL,
    TargetReductionPct  DECIMAL(5, 2) NOT NULL,
    TargetCO2e          DECIMAL(18, 4) NOT NULL,
    Status              VARCHAR(20) NOT NULL CONSTRAINT DF_ReductionTarget_Status DEFAULT 'Active',
    CONSTRAINT PK_ReductionTarget PRIMARY KEY CLUSTERED (TargetID),
    CONSTRAINT FK_ReductionTarget_Facility FOREIGN KEY (FacilityID)
        REFERENCES dbo.Facility (FacilityID),
    CONSTRAINT CK_ReductionTarget_Years CHECK (BaselineYear < TargetYear),
    CONSTRAINT CK_ReductionTarget_Pct CHECK (TargetReductionPct > 0 AND TargetReductionPct <= 100),
    CONSTRAINT CK_ReductionTarget_Baseline CHECK (BaselineCO2e > 0),
    CONSTRAINT CK_ReductionTarget_Status CHECK (Status IN ('Planned', 'Active', 'Achieved', 'Closed'))
);
GO

-- 6. Initiative
CREATE TABLE dbo.Initiative (
    InitiativeID                INT IDENTITY(1,1) NOT NULL,
    TargetID                    INT NULL,
    InitiativeName              VARCHAR(120) NOT NULL,
    Description                 VARCHAR(255) NULL,
    StartDate                   DATE NOT NULL,
    EndDate                     DATE NULL,
    EstimatedAnnualSavingCO2e   DECIMAL(18, 4) NOT NULL,
    Budget                      DECIMAL(14, 2) NOT NULL,
    Status                      VARCHAR(20) NOT NULL CONSTRAINT DF_Initiative_Status DEFAULT 'Active',
    CONSTRAINT PK_Initiative PRIMARY KEY CLUSTERED (InitiativeID),
    CONSTRAINT FK_Initiative_Target FOREIGN KEY (TargetID)
        REFERENCES dbo.ReductionTarget (TargetID),
    CONSTRAINT UQ_Initiative_Name UNIQUE (InitiativeName),
    CONSTRAINT CK_Initiative_Saving CHECK (EstimatedAnnualSavingCO2e >= 0),
    CONSTRAINT CK_Initiative_Budget CHECK (Budget >= 0),
    CONSTRAINT CK_Initiative_Status CHECK (Status IN ('Planned', 'Active', 'Completed', 'Cancelled'))
);
GO

-- 7. InitiativeFacility (Many-to-Many Junction Table between Initiative and Facility)
CREATE TABLE dbo.InitiativeFacility (
    InitiativeID        INT NOT NULL,
    FacilityID          INT NOT NULL,
    AssignedDate        DATE NOT NULL CONSTRAINT DF_InitiativeFacility_AssignedDate DEFAULT CAST(GETDATE() AS DATE),
    AllocatedSavingCO2e DECIMAL(18, 4) NOT NULL CONSTRAINT DF_InitiativeFacility_Saving DEFAULT 0,
    CONSTRAINT PK_InitiativeFacility PRIMARY KEY CLUSTERED (InitiativeID, FacilityID),
    CONSTRAINT FK_InitiativeFacility_Initiative FOREIGN KEY (InitiativeID)
        REFERENCES dbo.Initiative (InitiativeID),
    CONSTRAINT FK_InitiativeFacility_Facility FOREIGN KEY (FacilityID)
        REFERENCES dbo.Facility (FacilityID),
    CONSTRAINT CK_InitiativeFacility_Saving CHECK (AllocatedSavingCO2e >= 0)
);
GO
