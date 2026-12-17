# Carbon Footprint and ESG Reporting Tracker

A layered, database-backed Python console application built for tracking corporate carbon emissions, emission factors, reduction targets, decarbonisation initiatives, verification workflows, and verified ESG reports, with a MongoDB audit activity log.



---

## 1. Project Structure

```text
Final Capstone/
├── __init__.py
├── db.properties                          # SQL Server & MongoDB connection settings (no hardcoded credentials)
├── README.md
├── sql/
│   ├── 01_create_tables.sql               # 3NF T-SQL schema (7 tables + constraints)
│   ├── 02_sample_data.sql                 # >=5 rows per master table, 16 rows in ActivityRecord
│   └── 03_views_and_reports.sql           # vw_VerifiedEmissionsSummary + Reports R1, R2, R3
├── entity/                                # Encapsulated domain entities (_attr + @property)
│   ├── __init__.py
│   ├── Facility.py
│   ├── ActivityType.py
│   ├── EmissionFactor.py
│   ├── ActivityRecord.py
│   ├── ReductionTarget.py
│   ├── Initiative.py
│   └── InitiativeFacility.py
├── dao/                                   # Service interfaces (ABC) and DAO implementations
│   ├── __init__.py
│   ├── BaseServiceImpl.py                 # Shared cursor closing, validation & audit helper
│   ├── IFacilityService.py
│   ├── FacilityServiceImpl.py
│   ├── IActivityTypeService.py
│   ├── ActivityTypeServiceImpl.py
│   ├── IEmissionFactorService.py
│   ├── EmissionFactorServiceImpl.py
│   ├── IActivityRecordService.py
│   ├── ActivityRecordServiceImpl.py
│   ├── IReductionTargetService.py
│   ├── ReductionTargetServiceImpl.py
│   ├── IInitiativeService.py
│   ├── InitiativeServiceImpl.py
│   ├── IActivityLogService.py
│   └── ActivityLogServiceImpl.py          # MongoDB activity_log DAO
├── exception/                             # Custom exception hierarchy
│   ├── __init__.py
│   ├── CarbonTrackerException.py          # Base exception
│   ├── DatabaseConnectionException.py
│   ├── RecordNotFoundException.py
│   ├── FacilityNotFoundException.py
│   ├── ActivityTypeNotFoundException.py
│   ├── EmissionFactorNotFoundException.py
│   ├── ActivityRecordNotFoundException.py
│   ├── ReductionTargetNotFoundException.py
│   ├── InitiativeNotFoundException.py
│   ├── InvalidEmissionFactorException.py  # BR1 violation
│   ├── UnverifiedRecordException.py       # BR2 violation
│   ├── InvalidTargetYearException.py      # BR3 violation
│   ├── SelfVerificationException.py       # BR4 & lifecycle violation
│   └── ValidationException.py
├── util/
│   ├── __init__.py
│   ├── PropertyUtil.py                    # Reads db.properties
│   ├── DBConnUtil.py                      # Static SQL Server connection manager
│   └── MongoConnUtil.py                   # MongoDB connection helper
├── main/
│   ├── __init__.py
│   └── MainModule.py                      # Crash-proof menu-driven console app
└── tests/
    ├── __init__.py
    └── TestCarbonTracker.py               # 18 unit tests (TC01-TC08 + transactions + MongoDB)
```

---

## 2. Entity-Relationship (ER) Diagram (3NF — 7 Entities)

```mermaid
erDiagram
    Facility ||--o{ ActivityRecord : "logs"
    ActivityType ||--o{ ActivityRecord : "categorizes"
    ActivityType ||--o{ EmissionFactor : "defines annual factor"
    EmissionFactor ||--o{ ActivityRecord : "calculates CO2e"
    Facility ||--o{ ReductionTarget : "sets"
    ReductionTarget ||--o{ Initiative : "supported by"
    Initiative ||--o{ InitiativeFacility : "assigned via"
    Facility ||--o{ InitiativeFacility : "participates via"

    Facility {
        int FacilityID PK
        varchar FacilityName UK
        varchar Location
        varchar FacilityType
        datetime2 CreatedAt
    }
    ActivityType {
        int ActivityTypeID PK
        varchar TypeName UK
        varchar Unit
        varchar Scope
        varchar Description
    }
    EmissionFactor {
        int FactorID PK
        int ActivityTypeID FK
        int ApplicableYear
        decimal FactorValue
        varchar Source
    }
    ActivityRecord {
        int RecordID PK
        int FacilityID FK
        int ActivityTypeID FK
        int FactorID FK
        date ActivityDate
        int ActivityYear
        decimal Quantity
        decimal CO2eAmount
        varchar Status
        varchar EnteredBy
        varchar VerifiedBy
        datetime2 VerifiedAt
    }
    ReductionTarget {
        int TargetID PK
        int FacilityID FK
        varchar TargetName
        int BaselineYear
        int TargetYear
        decimal BaselineCO2e
        decimal TargetReductionPct
        decimal TargetCO2e
        varchar Status
    }
    Initiative {
        int InitiativeID PK
        int TargetID FK
        varchar InitiativeName UK
        date StartDate
        date EndDate
        decimal EstimatedAnnualSavingCO2e
        decimal Budget
        varchar Status
    }
    InitiativeFacility {
        int InitiativeID PK,FK
        int FacilityID PK,FK
        date AssignedDate
        decimal AllocatedSavingCO2e
    }
```

---

## 3. Business Rules & Functional Requirements Implemented

- **FR1**: Maintain Facilities and Activity Types (CRUD).
- **FR2**: Maintain annual Emission Factors per Activity Type.
- **FR3 & BR1**: Log Activity Data as `Draft`, automatically calculating `CO2eAmount = Quantity * FactorValue` strictly using the emission factor matching the activity's year (raises `InvalidEmissionFactorException` if missing).
- **FR4 & BR3**: Set Reduction Targets (`BaselineYear < TargetYear`, else `InvalidTargetYearException`), create Initiatives linked to multiple Facilities in one SQL transaction (`commit` / `rollback`), and estimate initiative savings (Section 4.8).
- **FR5 & BR4**: Lifecycle transitions `Draft -> Submitted -> Verified`; the user who entered a record cannot verify it (raises `SelfVerificationException`).
- **BR2 & Reports R1–R3**: Only `Verified` records appear in `vw_VerifiedEmissionsSummary` and Reports R1 (Emissions per Facility per Quarter), R2 (Progress Against Each Target), and R3 (Five Biggest Emission Sources).
- **MongoDB Activity Log (Section 3.5)**: Every successful SQL business operation writes an audit document (`operation_name`, `related_record_id`, `performed_by`, `timestamp`, `details`) to `activity_log`, supporting lookup by record ID, lookup by date range, and `$group` aggregation counts per operation type.

---

## 4. Setup & Running Instructions

### Prerequisites
- Python 3.13+
- Microsoft SQL Server / LocalDB (`ODBC Driver 18 for SQL Server`)
- MongoDB Server (local `mongodb://localhost:27017/`)
- Python packages:
  ```powershell
  pip install pyodbc pymongo pytest
  ```

### Database Setup (Run T-SQL Scripts in Order)
Execute the scripts in `sql/` against your SQL Server instance (via SSMS or `sqlcmd`):
1. `sql/01_create_tables.sql` — Creates `CarbonFootprintDB` and all 7 tables + constraints.
2. `sql/02_sample_data.sql` — Seeds master tables (5+ rows each) and 16 `ActivityRecord` rows.
3. `sql/03_views_and_reports.sql` — Creates `dbo.vw_VerifiedEmissionsSummary` and runs R1–R3 queries.

Update `db.properties` if your SQL Server instance, credentials, or MongoDB URI differ from defaults.

### Run the Console Application
```powershell
python main/MainModule.py
```
(or `python -m main.MainModule`)

### Run Unit Tests
```powershell
python -m unittest discover -s tests -p "Test*.py" -v
```
or with `pytest`:
```powershell
pytest -v
```

---

## 5. Demo Scenarios Walkthrough

- **Demo A1 (Year-specific emission factor)**: Log `1000 kWh` of Grid Electricity (`ActivityTypeID = 1`) in `2024` (factor `0.716` -> `716.0000 kg CO2e`) and `1000 kWh` in `2025` (factor `0.682` -> `682.0000 kg CO2e`).
- **Demo A2 (Verification gating on reports)**: Record ID `15` (`Submitted` by `clerk_ananya`) is excluded from Reports R1–R3 until a different actor (e.g., `verifier_rohit`) verifies it via Menu Option 4 -> 3. Attempting to verify as `clerk_ananya` raises `SelfVerificationException`.

---

## 6. Assumptions & Notes

1. `ActivityRecord.ActivityYear` is derived from `ActivityDate.year` to guarantee consistency between the transaction date and the annual `EmissionFactor` lookup (BR1).
2. `ReductionTarget` links to `FacilityID` so Report R2 compares each target against verified `TargetYear` emissions for that facility.
3. Monetary fields (`Budget`) and all CO2e/factor quantities use `decimal.Decimal` in Python and `DECIMAL` in SQL Server (no floating-point types).
4. **AI Assistant Disclosure**: An AI coding assistant was used to help scaffold and verify the layered codebase, SQL scripts, and unit tests; all modules follow the `Car_Connect` reference structure and capstone specification.
