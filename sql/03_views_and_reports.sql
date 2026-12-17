-- ============================================================================
-- Carbon Footprint and ESG Reporting Tracker - Views & Report Queries (T-SQL)
-- Enforces BR2: Only Verified entries appear in reports
-- ============================================================================

USE [CarbonFootprintDB];
GO

-- View supporting verified emissions reporting (BR2 enforced)
CREATE OR ALTER VIEW dbo.vw_VerifiedEmissionsSummary AS
SELECT
    ar.RecordID,
    ar.FacilityID,
    f.FacilityName,
    f.Location,
    f.FacilityType,
    ar.ActivityTypeID,
    atp.TypeName AS ActivityTypeName,
    atp.Unit,
    atp.Scope,
    ar.FactorID,
    ef.FactorValue,
    ar.ActivityDate,
    ar.ActivityYear,
    DATEPART(QUARTER, ar.ActivityDate) AS ActivityQuarter,
    ar.Quantity,
    ar.CO2eAmount,
    ar.EnteredBy,
    ar.VerifiedBy,
    ar.VerifiedAt
FROM dbo.ActivityRecord ar
INNER JOIN dbo.Facility f       ON ar.FacilityID = f.FacilityID
INNER JOIN dbo.ActivityType atp ON ar.ActivityTypeID = atp.ActivityTypeID
INNER JOIN dbo.EmissionFactor ef ON ar.FactorID = ef.FactorID
WHERE ar.Status = 'Verified';
GO

-- ============================================================================
-- R1: Emissions per facility per quarter
-- ============================================================================
SELECT
    FacilityID,
    FacilityName,
    ActivityYear,
    ActivityQuarter,
    COUNT(RecordID) AS VerifiedRecordCount,
    SUM(CO2eAmount) AS TotalCO2e
FROM dbo.vw_VerifiedEmissionsSummary
GROUP BY FacilityID, FacilityName, ActivityYear, ActivityQuarter
ORDER BY ActivityYear DESC, ActivityQuarter ASC, TotalCO2e DESC;
GO

-- ============================================================================
-- R2: Progress against each target
-- Compares baseline CO2e and target CO2e against verified CO2e in TargetYear
-- ============================================================================
SELECT
    rt.TargetID,
    rt.TargetName,
    f.FacilityName,
    rt.BaselineYear,
    rt.TargetYear,
    rt.BaselineCO2e,
    rt.TargetReductionPct,
    rt.TargetCO2e,
    ISNULL(SUM(v.CO2eAmount), 0) AS ActualTargetYearCO2e,
    (rt.BaselineCO2e - ISNULL(SUM(v.CO2eAmount), 0)) AS AchievedReductionCO2e,
    CASE
        WHEN (rt.BaselineCO2e - rt.TargetCO2e) > 0 THEN
            ROUND(
                ((rt.BaselineCO2e - ISNULL(SUM(v.CO2eAmount), 0))
                / (rt.BaselineCO2e - rt.TargetCO2e)) * 100.0,
                2
            )
        ELSE 0.00
    END AS ProgressPct,
    rt.Status
FROM dbo.ReductionTarget rt
INNER JOIN dbo.Facility f ON rt.FacilityID = f.FacilityID
LEFT JOIN dbo.vw_VerifiedEmissionsSummary v
    ON v.FacilityID = rt.FacilityID
   AND v.ActivityYear = rt.TargetYear
GROUP BY
    rt.TargetID,
    rt.TargetName,
    f.FacilityName,
    rt.BaselineYear,
    rt.TargetYear,
    rt.BaselineCO2e,
    rt.TargetReductionPct,
    rt.TargetCO2e,
    rt.Status
ORDER BY rt.TargetYear ASC, rt.TargetID ASC;
GO

-- ============================================================================
-- R3: Five biggest emission sources (verified records only)
-- ============================================================================
SELECT TOP 5
    FacilityName,
    ActivityTypeName,
    Scope,
    COUNT(RecordID) AS RecordCount,
    SUM(Quantity) AS TotalQuantity,
    MAX(Unit) AS Unit,
    SUM(CO2eAmount) AS TotalCO2e
FROM dbo.vw_VerifiedEmissionsSummary
GROUP BY FacilityName, ActivityTypeName, Scope
ORDER BY TotalCO2e DESC;
GO
