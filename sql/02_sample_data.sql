-- ============================================================================
-- Carbon Footprint and ESG Reporting Tracker - Sample Data (T-SQL)
-- At least 5 rows in each master table and >= 15 rows in ActivityRecord
-- ============================================================================

USE [CarbonFootprintDB];
GO

-- 1. Facility (5 rows)
INSERT INTO dbo.Facility (FacilityName, Location, FacilityType) VALUES
('Chennai Tech Campus',     'Chennai, India',       'Office'),
('Pune Manufacturing Hub',  'Pune, India',          'Manufacturing Plant'),
('Bengaluru Data Center',   'Bengaluru, India',     'Data Center'),
('Mumbai Logistics Depot',  'Mumbai, India',        'Warehouse'),
('Hyderabad R&D Lab',       'Hyderabad, India',     'Laboratory');
GO

-- 2. ActivityType (5 rows)
INSERT INTO dbo.ActivityType (TypeName, Unit, Scope, Description) VALUES
('Grid Electricity',    'kWh',      'Scope 2', 'Purchased grid electricity consumption'),
('Natural Gas Heating', 'therms',   'Scope 1', 'On-site natural gas combustion for heating'),
('Diesel Generator',    'liters',   'Scope 1', 'Backup diesel generator fuel usage'),
('Fleet Petrol',        'liters',   'Scope 1', 'Company-owned delivery and fleet vehicles'),
('Business Air Travel', 'km',       'Scope 3', 'Employee short/medium-haul air travel');
GO

-- 3. EmissionFactor (12 rows across 2024, 2025, 2026)
-- Supports Demo A1: same electricity quantity in two different years uses different factors!
INSERT INTO dbo.EmissionFactor (ActivityTypeID, ApplicableYear, FactorValue, Source) VALUES
-- Grid Electricity (ActivityTypeID = 1)
(1, 2024, 0.716000, 'CEA Grid Baseline 2024'),
(1, 2025, 0.682000, 'CEA Grid Baseline 2025'),
(1, 2026, 0.645000, 'CEA Grid Baseline 2026'),
-- Natural Gas Heating (ActivityTypeID = 2)
(2, 2024, 5.300000, 'EPA Emission Hub 2024'),
(2, 2025, 5.290000, 'EPA Emission Hub 2025'),
(2, 2026, 5.280000, 'EPA Emission Hub 2026'),
-- Diesel Generator (ActivityTypeID = 3)
(3, 2024, 2.680000, 'DEFRA Conversion Factors 2024'),
(3, 2025, 2.675000, 'DEFRA Conversion Factors 2025'),
(3, 2026, 2.670000, 'DEFRA Conversion Factors 2026'),
-- Fleet Petrol (ActivityTypeID = 4)
(4, 2025, 2.310000, 'DEFRA Conversion Factors 2025'),
(4, 2026, 2.295000, 'DEFRA Conversion Factors 2026'),
-- Business Air Travel (ActivityTypeID = 5)
(5, 2026, 0.158000, 'ICAO Carbon Calculator 2026');
GO

-- 4. ActivityRecord (16 rows across Draft, Submitted, Verified)
-- CO2eAmount = Quantity * FactorValue for the corresponding ActivityYear
INSERT INTO dbo.ActivityRecord
(FacilityID, ActivityTypeID, FactorID, ActivityDate, ActivityYear, Quantity, CO2eAmount, Status, EnteredBy, VerifiedBy, VerifiedAt, Notes)
VALUES
-- 2024 Verified records (baseline)
(1, 1, 1,  '2024-02-15', 2024, 10000.0000,  7160.0000, 'Verified',  'clerk_ananya', 'verifier_rohit', '2024-03-01T10:00:00', 'Q1 Chennai electricity'),
(2, 1, 1,  '2024-05-20', 2024, 25000.0000, 17900.0000, 'Verified',  'clerk_ananya', 'verifier_rohit', '2024-06-05T11:30:00', 'Q2 Pune plant electricity'),
(3, 1, 1,  '2024-08-10', 2024, 40000.0000, 28640.0000, 'Verified',  'clerk_vikram', 'verifier_rohit', '2024-09-02T09:15:00', 'Q3 Data center cooling power'),
-- 2025 Verified records
(1, 1, 2,  '2025-02-15', 2025, 10000.0000,  6820.0000, 'Verified',  'clerk_ananya', 'verifier_meera', '2025-03-04T14:20:00', 'Q1 Chennai electricity (2025 factor)'),
(2, 2, 5,  '2025-03-18', 2025,  1500.0000,  7935.0000, 'Verified',  'clerk_vikram', 'verifier_meera', '2025-04-02T16:00:00', 'Pune boiler natural gas'),
(3, 3, 8,  '2025-06-22', 2025,  2200.0000,  5885.0000, 'Verified',  'clerk_vikram', 'verifier_rohit', '2025-07-01T10:45:00', 'Bengaluru backup generator test'),
(4, 4, 10, '2025-09-12', 2025,  3000.0000,  6930.0000, 'Verified',  'clerk_ananya', 'verifier_rohit', '2025-10-03T12:10:00', 'Mumbai delivery fleet Q3'),
(5, 1, 2,  '2025-11-19', 2025, 12000.0000,  8184.0000, 'Verified',  'clerk_ananya', 'verifier_meera', '2025-12-01T09:00:00', 'Hyderabad lab power Q4'),
-- 2026 Verified records across Q1-Q4
(1, 1, 3,  '2026-01-25', 2026,  9500.0000,  6127.5000, 'Verified',  'clerk_ananya', 'verifier_rohit', '2026-02-05T10:00:00', 'Chennai Q1 electricity'),
(2, 1, 3,  '2026-02-14', 2026, 22000.0000, 14190.0000, 'Verified',  'clerk_vikram', 'verifier_meera', '2026-03-01T11:00:00', 'Pune Q1 electricity'),
(3, 1, 3,  '2026-04-18', 2026, 36000.0000, 23220.0000, 'Verified',  'clerk_ananya', 'verifier_rohit', '2026-05-03T15:30:00', 'Bengaluru Q2 electricity'),
(4, 4, 11, '2026-05-09', 2026,  2800.0000,  6426.0000, 'Verified',  'clerk_vikram', 'verifier_meera', '2026-06-01T13:15:00', 'Mumbai Q2 fleet fuel'),
(5, 2, 6,  '2026-07-21', 2026,   900.0000,  4752.0000, 'Verified',  'clerk_ananya', 'verifier_rohit', '2026-08-04T09:40:00', 'Hyderabad Q3 thermal load'),
(1, 5, 12, '2026-08-11', 2026, 15000.0000,  2370.0000, 'Verified',  'clerk_vikram', 'verifier_meera', '2026-09-02T17:00:00', 'Chennai Q3 business flights'),
-- Submitted and Draft records (Demo A2: excluded from reports until verified by another user)
(2, 3, 9,  '2026-10-12', 2026,  1800.0000,  4806.0000, 'Submitted', 'clerk_ananya', NULL,             NULL,                  'Pune Q4 diesel awaiting verification'),
(4, 1, 3,  '2026-11-05', 2026,  8000.0000,  5160.0000, 'Draft',     'clerk_vikram', NULL,             NULL,                  'Mumbai Q4 electricity draft');
GO

-- 5. ReductionTarget (5 rows; BaselineYear < TargetYear)
INSERT INTO dbo.ReductionTarget (FacilityID, TargetName, BaselineYear, TargetYear, BaselineCO2e, TargetReductionPct, TargetCO2e, Status) VALUES
(1, 'Chennai Net-Zero 2026 Phase 1',      2024, 2026, 10000.0000, 15.00,  8500.0000, 'Active'),
(2, 'Pune Industrial Efficiency 2026',    2024, 2026, 20000.0000, 20.00, 16000.0000, 'Active'),
(3, 'Bengaluru Green Cooling 2026',       2024, 2026, 28640.0000, 18.00, 23484.8000, 'Active'),
(4, 'Mumbai EV Fleet Transition 2026',    2025, 2026,  6930.0000, 10.00,  6237.0000, 'Active'),
(5, 'Hyderabad Lab Solar Target 2027',    2025, 2027,  8184.0000, 25.00,  6138.0000, 'Planned');
GO

-- 6. Initiative (5 rows)
INSERT INTO dbo.Initiative (TargetID, InitiativeName, Description, StartDate, EndDate, EstimatedAnnualSavingCO2e, Budget, Status) VALUES
(1, 'Rooftop Solar PV Array',        'Install 250 kWp solar panels across offices',       '2026-01-10', '2026-12-31', 4200.0000, 125000.00, 'Active'),
(2, 'Variable Speed Drive Motors',   'Upgrade plant HVAC and compressor drives',          '2026-02-01', '2026-11-30', 3800.0000,  85000.00, 'Active'),
(3, 'AI Liquid Cooling Retrofit',    'Replace legacy chillers with liquid cooling',       '2026-01-15', '2026-10-31', 5400.0000, 210000.00, 'Active'),
(4, 'Last-Mile EV Van Rollout',      'Convert 40% of diesel/petrol vans to EVs',          '2026-03-01', '2027-03-01', 1950.0000, 160000.00, 'Active'),
(5, 'Smart LED & Occupancy Sensors', 'Automated lighting and HVAC setback controls',      '2026-04-01', '2026-09-30', 1450.0000,  42000.00, 'Completed');
GO

-- 7. InitiativeFacility (6 rows — Many-to-Many assignments)
INSERT INTO dbo.InitiativeFacility (InitiativeID, FacilityID, AssignedDate, AllocatedSavingCO2e) VALUES
(1, 1, '2026-01-10', 2200.0000),
(1, 5, '2026-01-15', 2000.0000),
(2, 2, '2026-02-01', 3800.0000),
(3, 3, '2026-01-15', 5400.0000),
(4, 4, '2026-03-01', 1950.0000),
(5, 1, '2026-04-01',  750.0000),
(5, 5, '2026-04-01',  700.0000);
GO
