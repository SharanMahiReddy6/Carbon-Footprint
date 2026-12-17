from datetime import date, datetime, timezone
from decimal import Decimal
import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from dao.ActivityLogServiceImpl import ActivityLogServiceImpl
from dao.ActivityRecordServiceImpl import ActivityRecordServiceImpl
from dao.ActivityTypeServiceImpl import ActivityTypeServiceImpl
from dao.EmissionFactorServiceImpl import EmissionFactorServiceImpl
from dao.FacilityServiceImpl import FacilityServiceImpl
from dao.InitiativeServiceImpl import InitiativeServiceImpl
from dao.ReductionTargetServiceImpl import ReductionTargetServiceImpl
from entity.ActivityRecord import ActivityRecord
from entity.ActivityType import ActivityType
from entity.EmissionFactor import EmissionFactor
from entity.Facility import Facility
from entity.Initiative import Initiative
from entity.ReductionTarget import ReductionTarget
from exception.ActivityRecordNotFoundException import ActivityRecordNotFoundException
from exception.ActivityTypeNotFoundException import ActivityTypeNotFoundException
from exception.EmissionFactorNotFoundException import EmissionFactorNotFoundException
from exception.FacilityNotFoundException import FacilityNotFoundException
from exception.InitiativeNotFoundException import InitiativeNotFoundException
from exception.InvalidEmissionFactorException import InvalidEmissionFactorException
from exception.InvalidTargetYearException import InvalidTargetYearException
from exception.ReductionTargetNotFoundException import ReductionTargetNotFoundException
from exception.SelfVerificationException import SelfVerificationException
from exception.UnverifiedRecordException import UnverifiedRecordException
from exception.ValidationException import ValidationException
from util.PropertyUtil import PropertyUtil


class InMemoryMongoCursor:
    """Minimal cursor supporting .sort() and .limit() for testing ActivityLogServiceImpl."""

    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, field, direction):
        reverse = direction == -1
        self._docs.sort(key=lambda d: d.get(field, datetime.min.replace(tzinfo=timezone.utc)), reverse=reverse)
        return self

    def limit(self, count):
        self._docs = self._docs[:count]
        return self

    def __iter__(self):
        return iter(self._docs)


class InMemoryMongoCollection:
    """In-memory fake MongoDB collection implementing insert_one, find, aggregate."""

    def __init__(self):
        self.documents = []
        self._next_id = 1

    def insert_one(self, doc):
        stored = dict(doc)
        stored["_id"] = self._next_id
        self._next_id += 1
        self.documents.append(stored)

        class Result:
            inserted_id = stored["_id"]

        return Result()

    def find(self, query):
        matched = []
        for doc in self.documents:
            if not query:
                matched.append(dict(doc))
                continue
            if "related_record_id" in query:
                if doc.get("related_record_id") == query["related_record_id"]:
                    matched.append(dict(doc))
            elif "timestamp" in query:
                ts = doc.get("timestamp")
                gte = query["timestamp"].get("$gte")
                lte = query["timestamp"].get("$lte")
                if gte <= ts <= lte:
                    matched.append(dict(doc))
        return InMemoryMongoCursor(matched)

    def aggregate(self, pipeline):
        counts = {}
        for doc in self.documents:
            op = doc.get("operation_name")
            counts[op] = counts.get(op, 0) + 1
        results = [{"_id": op, "count": cnt} for op, cnt in counts.items()]
        results.sort(key=lambda r: (-r["count"], r["_id"]))
        return results


class FakeSQLCursor:
    """Scriptable fake pyodbc cursor backed by an InMemorySQLDatabase."""

    def __init__(self, db):
        self.db = db
        self.closed = False
        self.rowcount = 0
        self._results = []

    def execute(self, query, params=()):
        self._results, self.rowcount = self.db.execute(query, params)

    def fetchone(self):
        if not self._results:
            return None
        return self._results.pop(0)

    def fetchall(self):
        rows = list(self._results)
        self._results = []
        return rows

    def close(self):
        self.closed = True


class FakeSQLConnection:
    """Fake pyodbc connection tracking commit and rollback counts."""

    def __init__(self, db):
        self.db = db
        self.commits = 0
        self.rollbacks = 0
        self.cursors_created = []

    def cursor(self):
        cur = FakeSQLCursor(self.db)
        self.cursors_created.append(cur)
        return cur

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class InMemorySQLDatabase:
    """Lightweight relational store matching T-SQL queries used by DAOs."""

    def __init__(self):
        self.facilities = {
            1: (1, "Chennai Tech Campus", "Chennai, India", "Office", datetime(2026, 1, 1)),
            2: (2, "Pune Manufacturing Hub", "Pune, India", "Plant", datetime(2026, 1, 1)),
        }
        self.activity_types = {
            1: (1, "Grid Electricity", "kWh", "Scope 2", "Purchased electricity"),
            2: (2, "Diesel Generator", "liters", "Scope 1", "Backup diesel"),
        }
        self.emission_factors = {
            1: (1, 1, 2024, Decimal("0.716000"), "CEA 2024"),
            2: (2, 1, 2025, Decimal("0.682000"), "CEA 2025"),
            3: (3, 2, 2025, Decimal("2.675000"), "DEFRA 2025"),
        }
        self.activity_records = {
            1: (
                1, 1, 1, 1, date(2024, 2, 15), 2024,
                Decimal("10000.0000"), Decimal("7160.0000"),
                "Verified", "clerk_ananya", "verifier_rohit",
                datetime(2024, 3, 1), "Q1 verified", datetime(2024, 2, 15),
            ),
            2: (
                2, 2, 2, 3, date(2025, 4, 10), 2025,
                Decimal("1000.0000"), Decimal("2675.0000"),
                "Verified", "clerk_vikram", "verifier_meera",
                datetime(2025, 4, 12), "Q2 verified", datetime(2025, 4, 10),
            ),
            3: (
                3, 1, 1, 2, date(2025, 5, 20), 2025,
                Decimal("5000.0000"), Decimal("3410.0000"),
                "Submitted", "clerk_ananya", None,
                None, "Pending verification", datetime(2025, 5, 20),
            ),
        }
        self.reduction_targets = {
            1: (
                1, 1, "Chennai Net Zero 2025", 2024, 2025,
                Decimal("10000.0000"), Decimal("20.00"), Decimal("8000.0000"),
                "Active",
            )
        }
        self.initiatives = {
            1: (
                1, 1, "Rooftop Solar", "Solar panels",
                date(2025, 1, 1), date(2025, 12, 31),
                Decimal("3000.0000"), Decimal("100000.00"), "Active",
            )
        }
        self.initiative_facilities = [
            (1, 1, date(2025, 1, 1), Decimal("3000.0000")),
        ]
        self._seq = {
            "facility": 3,
            "activity_type": 3,
            "factor": 4,
            "record": 4,
            "target": 2,
            "initiative": 2,
        }

    def execute(self, query, params=()):
        q = " ".join(query.split())

        # --- Facility ---
        if "INSERT INTO dbo.Facility" in q:
            fid = self._seq["facility"]
            self._seq["facility"] += 1
            now = datetime(2026, 1, 15)
            self.facilities[fid] = (fid, params[0], params[1], params[2], now)
            return [(fid, now)], 1

        if "SELECT FacilityID FROM dbo.Facility WHERE FacilityID = ?" in q:
            fid = params[0]
            return ([(fid,)] if fid in self.facilities else []), 0

        if "SELECT FacilityID, FacilityName, Location, FacilityType, CreatedAt FROM dbo.Facility WHERE FacilityID = ?" in q:
            row = self.facilities.get(params[0])
            return ([row] if row else []), 0

        if "FROM dbo.Facility ORDER BY FacilityID ASC" in q:
            return [self.facilities[k] for k in sorted(self.facilities)], 0

        if "UPDATE dbo.Facility SET" in q:
            fid = params[3]
            if fid not in self.facilities:
                return [], 0
            old = self.facilities[fid]
            self.facilities[fid] = (fid, params[0], params[1], params[2], old[4])
            return [], 1

        if "DELETE FROM dbo.Facility WHERE FacilityID = ?" in q:
            if params[0] in self.facilities:
                del self.facilities[params[0]]
                return [], 1
            return [], 0

        # --- ActivityType ---
        if "INSERT INTO dbo.ActivityType" in q:
            atid = self._seq["activity_type"]
            self._seq["activity_type"] += 1
            self.activity_types[atid] = (atid, params[0], params[1], params[2], params[3])
            return [(atid,)], 1

        if "SELECT ActivityTypeID FROM dbo.ActivityType WHERE ActivityTypeID = ?" in q:
            atid = params[0]
            return ([(atid,)] if atid in self.activity_types else []), 0

        if "SELECT ActivityTypeID, TypeName, Unit, Scope, Description FROM dbo.ActivityType WHERE ActivityTypeID = ?" in q:
            row = self.activity_types.get(params[0])
            return ([row] if row else []), 0

        if "FROM dbo.ActivityType ORDER BY ActivityTypeID ASC" in q:
            return [self.activity_types[k] for k in sorted(self.activity_types)], 0

        if "UPDATE dbo.ActivityType SET" in q:
            atid = params[4]
            if atid not in self.activity_types:
                return [], 0
            self.activity_types[atid] = (atid, params[0], params[1], params[2], params[3])
            return [], 1

        if "DELETE FROM dbo.ActivityType WHERE ActivityTypeID = ?" in q:
            if params[0] in self.activity_types:
                del self.activity_types[params[0]]
                return [], 1
            return [], 0

        # --- EmissionFactor ---
        if "INSERT INTO dbo.EmissionFactor" in q:
            fid = self._seq["factor"]
            self._seq["factor"] += 1
            self.emission_factors[fid] = (fid, params[0], params[1], params[2], params[3])
            return [(fid,)], 1

        if "SELECT FactorID, FactorValue FROM dbo.EmissionFactor WHERE ActivityTypeID = ? AND ApplicableYear = ?" in q:
            for row in self.emission_factors.values():
                if row[1] == params[0] and row[2] == params[1]:
                    return [(row[0], row[3])], 0
            return [], 0

        if "SELECT FactorID, ActivityTypeID, ApplicableYear, FactorValue, Source FROM dbo.EmissionFactor WHERE ActivityTypeID = ? AND ApplicableYear = ?" in q:
            for row in self.emission_factors.values():
                if row[1] == params[0] and row[2] == params[1]:
                    return [row], 0
            return [], 0

        if "SELECT FactorID, ActivityTypeID, ApplicableYear, FactorValue, Source FROM dbo.EmissionFactor WHERE FactorID = ?" in q:
            row = self.emission_factors.get(params[0])
            return ([row] if row else []), 0

        if "FROM dbo.EmissionFactor ORDER BY ActivityTypeID ASC" in q:
            return list(self.emission_factors.values()), 0

        if "UPDATE dbo.EmissionFactor SET" in q:
            fid = params[2]
            if fid not in self.emission_factors:
                return [], 0
            old = self.emission_factors[fid]
            self.emission_factors[fid] = (fid, old[1], old[2], params[0], params[1])
            return [], 1

        # --- ActivityRecord ---
        if "INSERT INTO dbo.ActivityRecord" in q:
            rid = self._seq["record"]
            self._seq["record"] += 1
            now = datetime(2026, 2, 1)
            self.activity_records[rid] = (
                rid, params[0], params[1], params[2], params[3], params[4],
                params[5], params[6], "Draft", params[7], None, None, params[8], now,
            )
            return [(rid, now)], 1

        if "UPDATE dbo.ActivityRecord SET Status = 'Submitted'" in q:
            rid = params[0]
            row = self.activity_records.get(rid)
            if row and row[8] == "Draft":
                lst = list(row)
                lst[8] = "Submitted"
                self.activity_records[rid] = tuple(lst)
                return [], 1
            return [], 0

        if "UPDATE dbo.ActivityRecord SET Status = 'Verified'" in q:
            verifier, rid = params[0], params[1]
            row = self.activity_records.get(rid)
            if row and row[8] == "Submitted":
                lst = list(row)
                lst[8] = "Verified"
                lst[10] = verifier
                lst[11] = datetime(2026, 2, 2)
                self.activity_records[rid] = tuple(lst)
                return [], 1
            return [], 0

        if "FROM dbo.ActivityRecord WHERE RecordID = ?" in q:
            row = self.activity_records.get(params[0])
            return ([row] if row else []), 0

        if "FROM dbo.ActivityRecord WHERE Status = ?" in q:
            return [r for r in self.activity_records.values() if r[8] == params[0]], 0

        if "FROM dbo.ActivityRecord ORDER BY" in q:
            return list(self.activity_records.values()), 0

        # --- Reports (strictly Verified records only, matching vw_VerifiedEmissionsSummary) ---
        if "FROM dbo.vw_VerifiedEmissionsSummary GROUP BY FacilityID, FacilityName, ActivityYear, ActivityQuarter" in q:
            groups = {}
            for r in self.activity_records.values():
                if r[8] != "Verified":
                    continue
                fid = r[1]
                fname = self.facilities[fid][1]
                yr = r[5]
                qtr = (r[4].month - 1) // 3 + 1
                key = (fid, fname, yr, qtr)
                cnt, total = groups.get(key, (0, Decimal("0")))
                groups[key] = (cnt + 1, total + r[7])
            return [
                (k[0], k[1], k[2], k[3], v[0], v[1])
                for k, v in sorted(groups.items(), key=lambda item: (-item[0][2], item[0][3], -item[1][1]))
            ], 0

        if "FROM dbo.ReductionTarget rt INNER JOIN dbo.Facility f" in q:
            rows = []
            for rt in self.reduction_targets.values():
                fname = self.facilities[rt[1]][1]
                actual = sum(
                    (
                        r[7]
                        for r in self.activity_records.values()
                        if r[8] == "Verified" and r[1] == rt[1] and r[5] == rt[4]
                    ),
                    Decimal("0"),
                )
                achieved = rt[5] - actual
                denom = rt[5] - rt[7]
                pct = (achieved / denom * Decimal("100")).quantize(Decimal("0.01")) if denom > 0 else Decimal("0.00")
                rows.append(
                    (rt[0], rt[2], fname, rt[3], rt[4], rt[5], rt[6], rt[7], actual, achieved, pct, rt[8])
                )
            return rows, 0

        if "SELECT TOP 5 FacilityName, ActivityTypeName, Scope" in q:
            groups = {}
            for r in self.activity_records.values():
                if r[8] != "Verified":
                    continue
                fname = self.facilities[r[1]][1]
                at = self.activity_types[r[2]]
                key = (fname, at[1], at[3], at[2])
                cnt, qty, co2 = groups.get(key, (0, Decimal("0"), Decimal("0")))
                groups[key] = (cnt + 1, qty + r[6], co2 + r[7])
            ordered = sorted(groups.items(), key=lambda x: x[1][2], reverse=True)[:5]
            return [
                (k[0], k[1], k[2], v[0], v[1], k[3], v[2]) for k, v in ordered
            ], 0

        # --- ReductionTarget ---
        if "INSERT INTO dbo.ReductionTarget" in q:
            tid = self._seq["target"]
            self._seq["target"] += 1
            self.reduction_targets[tid] = (
                tid, params[0], params[1], params[2], params[3],
                params[4], params[5], params[6], params[7],
            )
            return [(tid,)], 1

        if "SELECT TargetID FROM dbo.ReductionTarget WHERE TargetID = ?" in q:
            tid = params[0]
            return ([(tid,)] if tid in self.reduction_targets else []), 0

        if "FROM dbo.ReductionTarget WHERE TargetID = ?" in q:
            row = self.reduction_targets.get(params[0])
            return ([row] if row else []), 0

        if "FROM dbo.ReductionTarget ORDER BY" in q:
            return list(self.reduction_targets.values()), 0

        if "UPDATE dbo.ReductionTarget SET" in q:
            tid = params[8]
            if tid not in self.reduction_targets:
                return [], 0
            self.reduction_targets[tid] = (
                tid, params[0], params[1], params[2], params[3],
                params[4], params[5], params[6], params[7],
            )
            return [], 1

        # --- Initiative & InitiativeFacility ---
        if "INSERT INTO dbo.Initiative " in q:
            iid = self._seq["initiative"]
            self._seq["initiative"] += 1
            self.initiatives[iid] = (
                iid, params[0], params[1], params[2], params[3],
                params[4], params[5], params[6], params[7],
            )
            return [(iid,)], 1

        if "INSERT INTO dbo.InitiativeFacility" in q:
            self.initiative_facilities.append(
                (params[0], params[1], params[2], params[3])
            )
            return [], 1

        if "SELECT InitiativeID FROM dbo.Initiative WHERE InitiativeID = ?" in q:
            iid = params[0]
            return ([(iid,)] if iid in self.initiatives else []), 0

        if "FROM dbo.Initiative WHERE InitiativeID = ?" in q:
            row = self.initiatives.get(params[0])
            return ([row] if row else []), 0

        if "FROM dbo.Initiative ORDER BY" in q:
            return list(self.initiatives.values()), 0

        if "FROM dbo.InitiativeFacility inf INNER JOIN dbo.Facility f" in q:
            iid = params[0]
            return [
                (link[1], self.facilities[link[1]][1], self.facilities[link[1]][2], link[2], link[3])
                for link in self.initiative_facilities
                if link[0] == iid
            ], 0

        raise AssertionError(f"Unhandled test SQL query: {q}")


class TestCarbonTracker(unittest.TestCase):
    """Comprehensive unit test suite covering TC01-TC08, transactions, and MongoDB log."""

    def setUp(self):
        self.db = InMemorySQLDatabase()
        self.conn = FakeSQLConnection(self.db)
        self.mongo_collection = InMemoryMongoCollection()
        self.log_service = ActivityLogServiceImpl(collection=self.mongo_collection)

        self.facility_service = FacilityServiceImpl(self.conn, self.log_service)
        self.activity_type_service = ActivityTypeServiceImpl(self.conn, self.log_service)
        self.factor_service = EmissionFactorServiceImpl(self.conn, self.log_service)
        self.record_service = ActivityRecordServiceImpl(self.conn, self.log_service)
        self.target_service = ReductionTargetServiceImpl(self.conn, self.log_service)
        self.initiative_service = InitiativeServiceImpl(self.conn, self.log_service)

    # -------------------------------------------------------------------------
    # TC01: BR1 - Emission factor for exact activity year
    # -------------------------------------------------------------------------
    def test_br1_allows_matching_year_and_uses_year_specific_factor_demo_a1(self):
        rec_2024 = self.record_service.log_activity_data(
            ActivityRecord(
                facility_id=1,
                activity_type_id=1,
                activity_date="2024-06-15",
                quantity=Decimal("1000"),
                entered_by="clerk_ananya",
            )
        )
        rec_2025 = self.record_service.log_activity_data(
            ActivityRecord(
                facility_id=1,
                activity_type_id=1,
                activity_date="2025-06-15",
                quantity=Decimal("1000"),
                entered_by="clerk_ananya",
            )
        )
        self.assertEqual(rec_2024.co2e_amount, Decimal("716.0000"))
        self.assertEqual(rec_2025.co2e_amount, Decimal("682.0000"))
        self.assertNotEqual(rec_2024.co2e_amount, rec_2025.co2e_amount)

    def test_br1_rejects_missing_emission_factor_for_activity_year(self):
        with self.assertRaises(InvalidEmissionFactorException):
            self.record_service.log_activity_data(
                ActivityRecord(
                    facility_id=1,
                    activity_type_id=1,
                    activity_date="2023-06-15",
                    quantity=Decimal("500"),
                    entered_by="clerk_ananya",
                )
            )

    # -------------------------------------------------------------------------
    # TC02: BR2 - Only verified entries appear in reports (and Demo A2)
    # -------------------------------------------------------------------------
    def test_br2_allows_verified_record_for_reporting(self):
        verified = self.record_service.get_verified_record_for_report(1)
        self.assertEqual(verified.status, "Verified")

    def test_br2_rejects_unverified_record_for_reporting(self):
        with self.assertRaises(UnverifiedRecordException):
            self.record_service.get_verified_record_for_report(3)

    def test_demo_a2_unverified_missing_from_report_until_verified(self):
        before_r1 = self.record_service.get_emissions_per_facility_per_quarter()
        q2_2025_before = [
            r for r in before_r1 if r["facility_id"] == 1 and r["year"] == 2025 and r["quarter"] == 2
        ]
        self.assertEqual(q2_2025_before, [])

        # Verify record 3 by a different person (clerk_ananya entered it)
        self.record_service.verify_activity_record(3, verifier="verifier_rohit")

        after_r1 = self.record_service.get_emissions_per_facility_per_quarter()
        q2_2025_after = [
            r for r in after_r1 if r["facility_id"] == 1 and r["year"] == 2025 and r["quarter"] == 2
        ]
        self.assertEqual(len(q2_2025_after), 1)
        self.assertEqual(q2_2025_after[0]["total_co2e"], Decimal("3410.0000"))

    # -------------------------------------------------------------------------
    # TC03: BR3 - Baseline year earlier than target year
    # -------------------------------------------------------------------------
    def test_br3_allows_valid_target_years(self):
        target = self.target_service.add_reduction_target(
            ReductionTarget(
                facility_id=2,
                target_name="Pune 2027 Goal",
                baseline_year=2025,
                target_year=2027,
                baseline_co2e=Decimal("10000"),
                target_reduction_pct=Decimal("25"),
            ),
            performed_by="analyst_dev",
        )
        self.assertEqual(target.target_co2e, Decimal("7500.0000"))

    def test_br3_rejects_baseline_year_not_earlier_than_target_year(self):
        with self.assertRaises(InvalidTargetYearException):
            self.target_service.add_reduction_target(
                ReductionTarget(
                    facility_id=1,
                    target_name="Invalid Same Year",
                    baseline_year=2026,
                    target_year=2026,
                    baseline_co2e=Decimal("5000"),
                    target_reduction_pct=Decimal("10"),
                )
            )
        with self.assertRaises(InvalidTargetYearException):
            self.target_service.add_reduction_target(
                ReductionTarget(
                    facility_id=1,
                    target_name="Invalid Reversed Years",
                    baseline_year=2027,
                    target_year=2025,
                    baseline_co2e=Decimal("5000"),
                    target_reduction_pct=Decimal("10"),
                )
            )

    # -------------------------------------------------------------------------
    # TC04: BR4 - Person who entered a record cannot verify it
    # -------------------------------------------------------------------------
    def test_br4_allows_different_verifier(self):
        verified = self.record_service.verify_activity_record(3, verifier="verifier_meera")
        self.assertEqual(verified.status, "Verified")
        self.assertEqual(verified.verified_by, "verifier_meera")

    def test_br4_rejects_self_verification_case_insensitive(self):
        with self.assertRaises(SelfVerificationException):
            self.record_service.verify_activity_record(3, verifier="CLERK_ANANYA")

    # -------------------------------------------------------------------------
    # TC05: Core logic - lifecycle transitions & calculations
    # -------------------------------------------------------------------------
    def test_core_logic_lifecycle_draft_to_submitted_to_verified(self):
        created = self.record_service.log_activity_data(
            ActivityRecord(
                facility_id=2,
                activity_type_id=2,
                activity_date="2025-07-10",
                quantity=Decimal("200.5"),
                entered_by="clerk_vikram",
            )
        )
        self.assertEqual(created.status, "Draft")
        self.assertEqual(created.co2e_amount, Decimal("536.3375"))

        # Cannot verify directly from Draft
        with self.assertRaises(SelfVerificationException):
            self.record_service.verify_activity_record(created.record_id, "verifier_rohit")

        submitted = self.record_service.submit_activity_record(
            created.record_id, submitted_by="clerk_vikram"
        )
        self.assertEqual(submitted.status, "Submitted")

        verified = self.record_service.verify_activity_record(
            created.record_id, verifier="verifier_rohit"
        )
        self.assertEqual(verified.status, "Verified")

    # -------------------------------------------------------------------------
    # TC06: Reports R1, R2, R3
    # -------------------------------------------------------------------------
    def test_reports_r1_r2_r3_return_expected_results(self):
        r1 = self.record_service.get_emissions_per_facility_per_quarter()
        self.assertEqual(len(r1), 2)
        self.assertEqual(r1[0]["year"], 2025)
        self.assertEqual(r1[0]["total_co2e"], Decimal("2675.0000"))

        r2 = self.record_service.get_progress_against_targets()
        self.assertEqual(len(r2), 1)
        self.assertEqual(r2[0]["target_name"], "Chennai Net Zero 2025")
        self.assertEqual(r2[0]["actual_target_year_co2e"], Decimal("0"))

        r3 = self.record_service.get_top_five_emission_sources()
        self.assertEqual(len(r3), 2)
        self.assertEqual(r3[0]["facility_name"], "Chennai Tech Campus")
        self.assertEqual(r3[0]["total_co2e"], Decimal("7160.0000"))

    # -------------------------------------------------------------------------
    # TC07: Exceptions - Non-existent IDs raise NotFound exceptions
    # -------------------------------------------------------------------------
    def test_not_found_exceptions_for_missing_ids(self):
        with self.assertRaises(FacilityNotFoundException):
            self.facility_service.get_facility_by_id(999)
        with self.assertRaises(ActivityTypeNotFoundException):
            self.activity_type_service.get_activity_type_by_id(999)
        with self.assertRaises(EmissionFactorNotFoundException):
            self.factor_service.get_emission_factor_by_id(999)
        with self.assertRaises(ActivityRecordNotFoundException):
            self.record_service.get_activity_record_by_id(999)
        with self.assertRaises(ReductionTargetNotFoundException):
            self.target_service.get_reduction_target_by_id(999)
        with self.assertRaises(InitiativeNotFoundException):
            self.initiative_service.get_initiative_by_id(999)

    # -------------------------------------------------------------------------
    # TC08: Validation - empty / negative / invalid inputs rejected
    # -------------------------------------------------------------------------
    def test_validation_rejects_empty_and_invalid_inputs(self):
        with self.assertRaises(ValidationException):
            self.facility_service.add_facility(Facility(facility_name="  ", location="NY", facility_type="Office"))
        with self.assertRaises(ValidationException):
            self.activity_type_service.add_activity_type(
                ActivityType(type_name="Steam", unit="kg", scope="Scope 9")
            )
        with self.assertRaises(ValidationException):
            self.record_service.log_activity_data(
                ActivityRecord(
                    facility_id=1,
                    activity_type_id=1,
                    activity_date="2025-99-99",
                    quantity=Decimal("100"),
                    entered_by="clerk_ananya",
                )
            )
        with self.assertRaises(ValidationException):
            self.record_service.log_activity_data(
                ActivityRecord(
                    facility_id=1,
                    activity_type_id=1,
                    activity_date="2025-05-01",
                    quantity=Decimal("-50"),
                    entered_by="clerk_ananya",
                )
            )

    # -------------------------------------------------------------------------
    # Multi-table Transaction (Section 3.2) & Optional Extra (Section 4.8)
    # -------------------------------------------------------------------------
    def test_initiative_transaction_commits_and_rolls_back_on_error(self):
        commits_before = self.conn.commits
        created = self.initiative_service.create_initiative_with_facilities(
            Initiative(
                target_id=1,
                initiative_name="Heat Pump Upgrade",
                description="Electrify boilers",
                start_date="2026-01-01",
                end_date="2026-12-31",
                estimated_annual_saving_co2e=Decimal("2500"),
                budget=Decimal("50000.00"),
                status="Active",
            ),
            [(1, Decimal("1500")), (2, Decimal("1000"))],
            performed_by="analyst_dev",
        )
        self.assertEqual(self.conn.commits, commits_before + 1)
        linked = self.initiative_service.get_facilities_for_initiative(created.initiative_id)
        self.assertEqual(len(linked), 2)

        estimate = self.initiative_service.estimate_initiative_saving(created.initiative_id)
        self.assertEqual(estimate["facility_count"], 2)
        self.assertEqual(estimate["annual_allocated_saving_co2e"], Decimal("2500.0000"))

        rollbacks_before = self.conn.rollbacks
        with self.assertRaises(FacilityNotFoundException):
            self.initiative_service.create_initiative_with_facilities(
                Initiative(
                    initiative_name="Failing Initiative",
                    start_date="2026-01-01",
                    estimated_annual_saving_co2e=Decimal("1000"),
                    budget=Decimal("10000.00"),
                ),
                [(1, Decimal("500")), (999, Decimal("500"))],
            )
        self.assertEqual(self.conn.rollbacks, rollbacks_before + 1)

    # -------------------------------------------------------------------------
    # MongoDB Activity Log (Section 3.5)
    # -------------------------------------------------------------------------
    def test_mongodb_activity_log_insert_find_and_aggregate(self):
        created_fac = self.facility_service.add_facility(
            Facility(facility_name="Delhi Office", location="Delhi", facility_type="Office"),
            performed_by="analyst_dev",
        )
        created_rec = self.record_service.log_activity_data(
            ActivityRecord(
                facility_id=created_fac.facility_id,
                activity_type_id=1,
                activity_date="2025-08-01",
                quantity=Decimal("100"),
                entered_by="clerk_ananya",
            )
        )
        self.record_service.submit_activity_record(created_rec.record_id, "clerk_ananya")
        self.record_service.verify_activity_record(created_rec.record_id, verifier="verifier_rohit")

        all_logs = self.log_service.get_all_logs()
        self.assertEqual(len(all_logs), 4)

        by_rec = self.log_service.find_logs_by_record_id(created_rec.record_id)
        self.assertEqual(len(by_rec), 3)
        ops_for_rec = {doc["operation_name"] for doc in by_rec}
        self.assertEqual(
            ops_for_rec,
            {"CREATE_ACTIVITY_RECORD", "SUBMIT_ACTIVITY_RECORD", "VERIFY_ACTIVITY_RECORD"},
        )

        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        by_date = self.log_service.find_logs_by_date_range(today_str, today_str)
        self.assertEqual(len(by_date), 4)

        counts = self.log_service.count_operations_by_type()
        count_map = {c["operation_name"]: c["count"] for c in counts}
        self.assertEqual(count_map["CREATE_FACILITY"], 1)
        self.assertEqual(count_map["CREATE_ACTIVITY_RECORD"], 1)
        self.assertEqual(count_map["SUBMIT_ACTIVITY_RECORD"], 1)
        self.assertEqual(count_map["VERIFY_ACTIVITY_RECORD"], 1)

    # -------------------------------------------------------------------------
    # Entity encapsulation, cursor closing, and PropertyUtil
    # -------------------------------------------------------------------------
    def test_entity_properties_use_private_attributes_and_decimal(self):
        fac = Facility()
        fac.facility_name = "Test Site"
        self.assertEqual(fac._facility_name, "Test Site")
        self.assertEqual(fac.facility_name, "Test Site")

        ef = EmissionFactor(activity_type_id=1, applicable_year=2026, factor_value="0.645")
        self.assertIsInstance(ef.factor_value, Decimal)
        self.assertEqual(ef.factor_value, Decimal("0.645"))

    def test_cursors_are_closed_after_dao_operations(self):
        self.facility_service.get_all_facilities()
        self.assertTrue(all(cur.closed for cur in self.conn.cursors_created))

    def test_property_util_reads_sql_and_mongo_settings(self):
        conn_str = PropertyUtil.get_property_string()
        self.assertIn("DATABASE=CarbonFootprintDB", conn_str)
        uri, db_name, coll = PropertyUtil.get_mongo_properties()
        self.assertEqual(db_name, "carbon_tracker_db")
        self.assertEqual(coll, "activity_log")


if __name__ == "__main__":
    unittest.main()
