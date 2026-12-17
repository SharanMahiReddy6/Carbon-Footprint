from decimal import Decimal

from dao.BaseServiceImpl import BaseServiceImpl
from dao.IActivityRecordService import IActivityRecordService
from entity.ActivityRecord import ActivityRecord
from exception.ActivityRecordNotFoundException import ActivityRecordNotFoundException
from exception.ActivityTypeNotFoundException import ActivityTypeNotFoundException
from exception.FacilityNotFoundException import FacilityNotFoundException
from exception.InvalidEmissionFactorException import InvalidEmissionFactorException
from exception.SelfVerificationException import SelfVerificationException
from exception.UnverifiedRecordException import UnverifiedRecordException
from exception.ValidationException import ValidationException


class ActivityRecordServiceImpl(BaseServiceImpl, IActivityRecordService):
    """SQL Server DAO implementation for ActivityRecord, verification, and reports."""

    VALID_STATUSES = ("Draft", "Submitted", "Verified")

    @staticmethod
    def _map_row(row) -> ActivityRecord:
        return ActivityRecord(
            record_id=row[0],
            facility_id=row[1],
            activity_type_id=row[2],
            factor_id=row[3],
            activity_date=row[4],
            activity_year=row[5],
            quantity=Decimal(str(row[6])),
            co2e_amount=Decimal(str(row[7])),
            status=row[8],
            entered_by=row[9],
            verified_by=row[10],
            verified_at=row[11],
            notes=row[12] or "",
            created_at=row[13],
        )

    def log_activity_data(self, record: ActivityRecord) -> ActivityRecord:
        """FR3 & BR1: Log activity as Draft and calculate CO2e using the activity year's factor."""
        facility_id = self._require_positive_int(record.facility_id, "Facility ID")
        activity_type_id = self._require_positive_int(
            record.activity_type_id, "ActivityType ID"
        )
        activity_date = self._parse_date(record.activity_date, "Activity date")
        activity_year = activity_date.year
        quantity = self._require_decimal(record.quantity, "Quantity")
        entered_by = self._require_non_empty(record.entered_by, "Entered by")
        notes = (record.notes or "").strip()

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    "SELECT FacilityID FROM dbo.Facility WHERE FacilityID = ?",
                    (facility_id,),
                )
                if cursor.fetchone() is None:
                    raise FacilityNotFoundException(
                        f"Facility with ID {facility_id} not found."
                    )

                cursor.execute(
                    "SELECT ActivityTypeID FROM dbo.ActivityType WHERE ActivityTypeID = ?",
                    (activity_type_id,),
                )
                if cursor.fetchone() is None:
                    raise ActivityTypeNotFoundException(
                        f"ActivityType with ID {activity_type_id} not found."
                    )

                # BR1: Strictly select the emission factor matching the activity's year
                cursor.execute(
                    """
                    SELECT FactorID, FactorValue
                    FROM dbo.EmissionFactor
                    WHERE ActivityTypeID = ? AND ApplicableYear = ?
                    """,
                    (activity_type_id, activity_year),
                )
                factor_row = cursor.fetchone()
                if factor_row is None:
                    raise InvalidEmissionFactorException(
                        f"No emission factor found for ActivityType ID {activity_type_id} in year {activity_year}."
                    )

                factor_id = factor_row[0]
                factor_value = Decimal(str(factor_row[1]))
                co2e_amount = (quantity * factor_value).quantize(Decimal("0.0001"))

                cursor.execute(
                    """
                    INSERT INTO dbo.ActivityRecord
                    (FacilityID, ActivityTypeID, FactorID, ActivityDate, ActivityYear,
                     Quantity, CO2eAmount, Status, EnteredBy, Notes)
                    OUTPUT INSERTED.RecordID, INSERTED.CreatedAt
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'Draft', ?, ?)
                    """,
                    (
                        facility_id,
                        activity_type_id,
                        factor_id,
                        activity_date,
                        activity_year,
                        quantity,
                        co2e_amount,
                        entered_by,
                        notes,
                    ),
                )
                inserted = cursor.fetchone()
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        record.record_id = inserted[0]
        record.factor_id = factor_id
        record.activity_date = activity_date
        record.activity_year = activity_year
        record.quantity = quantity
        record.co2e_amount = co2e_amount
        record.status = "Draft"
        record.entered_by = entered_by
        record.created_at = inserted[1]

        self._record_audit(
            "CREATE_ACTIVITY_RECORD",
            record.record_id,
            entered_by,
            {
                "facility_id": facility_id,
                "activity_type_id": activity_type_id,
                "activity_year": activity_year,
                "quantity": str(quantity),
                "factor_value": str(factor_value),
                "co2e_amount": str(co2e_amount),
                "status": "Draft",
            },
        )
        return record

    def submit_activity_record(
        self, record_id: int, submitted_by: str
    ) -> ActivityRecord:
        """Transition a Draft activity record to Submitted."""
        rid = self._require_positive_int(record_id, "Record ID")
        actor = self._require_non_empty(submitted_by, "Submitted by")
        existing = self.get_activity_record_by_id(rid)

        if existing.status != "Draft":
            raise SelfVerificationException(
                f"Record ID {rid} cannot be submitted from status '{existing.status}'. Only 'Draft' records can be submitted."
            )

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    UPDATE dbo.ActivityRecord
                    SET Status = 'Submitted'
                    WHERE RecordID = ? AND Status = 'Draft'
                    """,
                    (rid,),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise ActivityRecordNotFoundException(
                        f"ActivityRecord with ID {rid} not found or not in Draft state."
                    )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "SUBMIT_ACTIVITY_RECORD",
            rid,
            actor,
            {"previous_status": "Draft", "new_status": "Submitted"},
        )
        return self.get_activity_record_by_id(rid)

    def verify_activity_record(
        self, record_id: int, verifier: str
    ) -> ActivityRecord:
        """FR5 & BR4: Verify a Submitted record; reject self-verification."""
        rid = self._require_positive_int(record_id, "Record ID")
        verifier_name = self._require_non_empty(verifier, "Verifier")
        existing = self.get_activity_record_by_id(rid)

        if existing.status != "Submitted":
            raise SelfVerificationException(
                f"Record ID {rid} has status '{existing.status}'. Only 'Submitted' records can be verified."
            )

        if verifier_name.strip().lower() == existing.entered_by.strip().lower():
            raise SelfVerificationException(
                f"User '{verifier_name}' cannot verify Record ID {rid} because they entered it (BR4)."
            )

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    UPDATE dbo.ActivityRecord
                    SET Status = 'Verified',
                        VerifiedBy = ?,
                        VerifiedAt = SYSUTCDATETIME()
                    WHERE RecordID = ? AND Status = 'Submitted'
                    """,
                    (verifier_name, rid),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise ActivityRecordNotFoundException(
                        f"ActivityRecord with ID {rid} not found or not in Submitted state."
                    )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "VERIFY_ACTIVITY_RECORD",
            rid,
            verifier_name,
            {
                "entered_by": existing.entered_by,
                "verified_by": verifier_name,
                "co2e_amount": str(existing.co2e_amount),
            },
        )
        return self.get_activity_record_by_id(rid)

    def get_activity_record_by_id(self, record_id: int) -> ActivityRecord:
        rid = self._require_positive_int(record_id, "Record ID")
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT RecordID, FacilityID, ActivityTypeID, FactorID, ActivityDate,
                       ActivityYear, Quantity, CO2eAmount, Status, EnteredBy,
                       VerifiedBy, VerifiedAt, Notes, CreatedAt
                FROM dbo.ActivityRecord
                WHERE RecordID = ?
                """,
                (rid,),
            )
            row = cursor.fetchone()

        if row is None:
            raise ActivityRecordNotFoundException(
                f"ActivityRecord with ID {rid} not found."
            )
        return self._map_row(row)

    def get_all_activity_records(
        self, status_filter: str = None
    ) -> list[ActivityRecord]:
        if status_filter is not None:
            cleaned = status_filter.strip()
            if cleaned not in self.VALID_STATUSES:
                raise ValidationException(
                    f"Invalid status filter '{cleaned}'. Must be one of: {', '.join(self.VALID_STATUSES)}."
                )
            query = """
                SELECT RecordID, FacilityID, ActivityTypeID, FactorID, ActivityDate,
                       ActivityYear, Quantity, CO2eAmount, Status, EnteredBy,
                       VerifiedBy, VerifiedAt, Notes, CreatedAt
                FROM dbo.ActivityRecord
                WHERE Status = ?
                ORDER BY ActivityDate DESC, RecordID DESC
            """
            params = (cleaned,)
        else:
            query = """
                SELECT RecordID, FacilityID, ActivityTypeID, FactorID, ActivityDate,
                       ActivityYear, Quantity, CO2eAmount, Status, EnteredBy,
                       VerifiedBy, VerifiedAt, Notes, CreatedAt
                FROM dbo.ActivityRecord
                ORDER BY ActivityDate DESC, RecordID DESC
            """
            params = ()

        with self._cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
        return [self._map_row(row) for row in rows]

    def get_verified_record_for_report(self, record_id: int) -> ActivityRecord:
        """Enforce BR2: raise UnverifiedRecordException if record is not Verified."""
        record = self.get_activity_record_by_id(record_id)
        if record.status != "Verified":
            raise UnverifiedRecordException(
                f"Record ID {record_id} has status '{record.status}' and cannot appear in verified reports (BR2)."
            )
        return record

    def get_emissions_per_facility_per_quarter(self) -> list[dict]:
        """Report R1: Emissions per facility per quarter (verified entries only)."""
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    FacilityID,
                    FacilityName,
                    ActivityYear,
                    ActivityQuarter,
                    COUNT(RecordID) AS VerifiedRecordCount,
                    SUM(CO2eAmount) AS TotalCO2e
                FROM dbo.vw_VerifiedEmissionsSummary
                GROUP BY FacilityID, FacilityName, ActivityYear, ActivityQuarter
                ORDER BY ActivityYear DESC, ActivityQuarter ASC, TotalCO2e DESC
                """
            )
            rows = cursor.fetchall()

        return [
            {
                "facility_id": row[0],
                "facility_name": row[1],
                "year": row[2],
                "quarter": row[3],
                "record_count": row[4],
                "total_co2e": Decimal(str(row[5])),
            }
            for row in rows
        ]

    def get_progress_against_targets(self) -> list[dict]:
        """Report R2: Progress against each reduction target (verified entries only)."""
        with self._cursor() as cursor:
            cursor.execute(
                """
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
                    rt.TargetID, rt.TargetName, f.FacilityName,
                    rt.BaselineYear, rt.TargetYear, rt.BaselineCO2e,
                    rt.TargetReductionPct, rt.TargetCO2e, rt.Status
                ORDER BY rt.TargetYear ASC, rt.TargetID ASC
                """
            )
            rows = cursor.fetchall()

        return [
            {
                "target_id": row[0],
                "target_name": row[1],
                "facility_name": row[2],
                "baseline_year": row[3],
                "target_year": row[4],
                "baseline_co2e": Decimal(str(row[5])),
                "target_reduction_pct": Decimal(str(row[6])),
                "target_co2e": Decimal(str(row[7])),
                "actual_target_year_co2e": Decimal(str(row[8])),
                "achieved_reduction_co2e": Decimal(str(row[9])),
                "progress_pct": Decimal(str(row[10])),
                "status": row[11],
            }
            for row in rows
        ]

    def get_top_five_emission_sources(self) -> list[dict]:
        """Report R3: Five biggest verified emission sources."""
        with self._cursor() as cursor:
            cursor.execute(
                """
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
                ORDER BY TotalCO2e DESC
                """
            )
            rows = cursor.fetchall()

        return [
            {
                "facility_name": row[0],
                "activity_type_name": row[1],
                "scope": row[2],
                "record_count": row[3],
                "total_quantity": Decimal(str(row[4])),
                "unit": row[5],
                "total_co2e": Decimal(str(row[6])),
            }
            for row in rows
        ]
