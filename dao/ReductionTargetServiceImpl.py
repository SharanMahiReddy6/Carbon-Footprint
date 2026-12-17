from decimal import Decimal

from dao.BaseServiceImpl import BaseServiceImpl
from dao.IReductionTargetService import IReductionTargetService
from entity.ReductionTarget import ReductionTarget
from exception.FacilityNotFoundException import FacilityNotFoundException
from exception.InvalidTargetYearException import InvalidTargetYearException
from exception.ReductionTargetNotFoundException import ReductionTargetNotFoundException
from exception.ValidationException import ValidationException


class ReductionTargetServiceImpl(BaseServiceImpl, IReductionTargetService):
    """SQL Server DAO implementation for ReductionTarget operations."""

    VALID_STATUSES = ("Planned", "Active", "Achieved", "Closed")

    @staticmethod
    def _map_row(row) -> ReductionTarget:
        return ReductionTarget(
            target_id=row[0],
            facility_id=row[1],
            target_name=row[2],
            baseline_year=row[3],
            target_year=row[4],
            baseline_co2e=Decimal(str(row[5])),
            target_reduction_pct=Decimal(str(row[6])),
            target_co2e=Decimal(str(row[7])),
            status=row[8],
        )

    def _validate_target_fields(self, target: ReductionTarget):
        facility_id = self._require_positive_int(target.facility_id, "Facility ID")
        target_name = self._require_non_empty(target.target_name, "Target name")
        baseline_year = self._require_positive_int(
            target.baseline_year, "Baseline year"
        )
        target_year = self._require_positive_int(target.target_year, "Target year")

        # BR3: Baseline year must be strictly earlier than target year
        if baseline_year >= target_year:
            raise InvalidTargetYearException(
                f"Baseline year ({baseline_year}) must be earlier than target year ({target_year})."
            )

        baseline_co2e = self._require_decimal(target.baseline_co2e, "Baseline CO2e")
        reduction_pct = self._require_decimal(
            target.target_reduction_pct, "Target reduction percentage"
        )
        if reduction_pct > Decimal("100"):
            raise ValidationException(
                "Target reduction percentage cannot exceed 100%."
            )

        status = self._require_non_empty(target.status or "Active", "Status")
        if status not in self.VALID_STATUSES:
            raise ValidationException(
                f"Invalid target status '{status}'. Must be one of: {', '.join(self.VALID_STATUSES)}."
            )

        target_co2e = (
            baseline_co2e * (Decimal("100") - reduction_pct) / Decimal("100")
        ).quantize(Decimal("0.0001"))

        return (
            facility_id,
            target_name,
            baseline_year,
            target_year,
            baseline_co2e,
            reduction_pct,
            target_co2e,
            status,
        )

    def add_reduction_target(
        self, target: ReductionTarget, performed_by: str = "system"
    ) -> ReductionTarget:
        (
            facility_id,
            target_name,
            baseline_year,
            target_year,
            baseline_co2e,
            reduction_pct,
            target_co2e,
            status,
        ) = self._validate_target_fields(target)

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
                    """
                    INSERT INTO dbo.ReductionTarget
                    (FacilityID, TargetName, BaselineYear, TargetYear,
                     BaselineCO2e, TargetReductionPct, TargetCO2e, Status)
                    OUTPUT INSERTED.TargetID
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        facility_id,
                        target_name,
                        baseline_year,
                        target_year,
                        baseline_co2e,
                        reduction_pct,
                        target_co2e,
                        status,
                    ),
                )
                row = cursor.fetchone()
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        target.target_id = row[0]
        target.target_co2e = target_co2e
        self._record_audit(
            "CREATE_REDUCTION_TARGET",
            target.target_id,
            performed_by,
            {
                "facility_id": facility_id,
                "target_name": target_name,
                "baseline_year": baseline_year,
                "target_year": target_year,
                "target_co2e": str(target_co2e),
            },
        )
        return target

    def get_reduction_target_by_id(self, target_id: int) -> ReductionTarget:
        tid = self._require_positive_int(target_id, "Target ID")
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT TargetID, FacilityID, TargetName, BaselineYear, TargetYear,
                       BaselineCO2e, TargetReductionPct, TargetCO2e, Status
                FROM dbo.ReductionTarget
                WHERE TargetID = ?
                """,
                (tid,),
            )
            row = cursor.fetchone()

        if row is None:
            raise ReductionTargetNotFoundException(
                f"ReductionTarget with ID {tid} not found."
            )
        return self._map_row(row)

    def get_all_reduction_targets(self) -> list[ReductionTarget]:
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT TargetID, FacilityID, TargetName, BaselineYear, TargetYear,
                       BaselineCO2e, TargetReductionPct, TargetCO2e, Status
                FROM dbo.ReductionTarget
                ORDER BY TargetYear ASC, TargetID ASC
                """
            )
            rows = cursor.fetchall()
        return [self._map_row(row) for row in rows]

    def update_reduction_target(
        self, target: ReductionTarget, performed_by: str = "system"
    ) -> ReductionTarget:
        tid = self._require_positive_int(target.target_id, "Target ID")
        (
            facility_id,
            target_name,
            baseline_year,
            target_year,
            baseline_co2e,
            reduction_pct,
            target_co2e,
            status,
        ) = self._validate_target_fields(target)

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    UPDATE dbo.ReductionTarget
                    SET FacilityID = ?, TargetName = ?, BaselineYear = ?, TargetYear = ?,
                        BaselineCO2e = ?, TargetReductionPct = ?, TargetCO2e = ?, Status = ?
                    WHERE TargetID = ?
                    """,
                    (
                        facility_id,
                        target_name,
                        baseline_year,
                        target_year,
                        baseline_co2e,
                        reduction_pct,
                        target_co2e,
                        status,
                        tid,
                    ),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise ReductionTargetNotFoundException(
                        f"ReductionTarget with ID {tid} not found."
                    )
                self.connection.commit()
            except ReductionTargetNotFoundException:
                raise
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "UPDATE_REDUCTION_TARGET",
            tid,
            performed_by,
            {"target_name": target_name, "status": status, "target_co2e": str(target_co2e)},
        )
        return self.get_reduction_target_by_id(tid)
