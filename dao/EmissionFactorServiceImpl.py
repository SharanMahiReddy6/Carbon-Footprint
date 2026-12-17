from decimal import Decimal

from dao.BaseServiceImpl import BaseServiceImpl
from dao.IEmissionFactorService import IEmissionFactorService
from entity.EmissionFactor import EmissionFactor
from exception.ActivityTypeNotFoundException import ActivityTypeNotFoundException
from exception.EmissionFactorNotFoundException import EmissionFactorNotFoundException
from exception.InvalidEmissionFactorException import InvalidEmissionFactorException
from exception.ValidationException import ValidationException


class EmissionFactorServiceImpl(BaseServiceImpl, IEmissionFactorService):
    """SQL Server DAO implementation for EmissionFactor operations."""

    @staticmethod
    def _map_row(row) -> EmissionFactor:
        return EmissionFactor(
            factor_id=row[0],
            activity_type_id=row[1],
            applicable_year=row[2],
            factor_value=Decimal(str(row[3])),
            source=row[4],
        )

    def _validate_year(self, year) -> int:
        parsed = self._require_positive_int(year, "Applicable year")
        if parsed < 1990 or parsed > 2100:
            raise ValidationException(
                "Applicable year must be between 1990 and 2100."
            )
        return parsed

    def _ensure_activity_type_exists(self, cursor, activity_type_id: int):
        cursor.execute(
            "SELECT ActivityTypeID FROM dbo.ActivityType WHERE ActivityTypeID = ?",
            (activity_type_id,),
        )
        if cursor.fetchone() is None:
            raise ActivityTypeNotFoundException(
                f"ActivityType with ID {activity_type_id} not found."
            )

    def add_emission_factor(
        self, factor: EmissionFactor, performed_by: str = "system"
    ) -> EmissionFactor:
        atid = self._require_positive_int(
            factor.activity_type_id, "ActivityType ID"
        )
        year = self._validate_year(factor.applicable_year)
        factor_value = self._require_decimal(factor.factor_value, "Factor value")
        source = self._require_non_empty(factor.source, "Source")

        with self._cursor() as cursor:
            try:
                self._ensure_activity_type_exists(cursor, atid)
                cursor.execute(
                    """
                    INSERT INTO dbo.EmissionFactor
                    (ActivityTypeID, ApplicableYear, FactorValue, Source)
                    OUTPUT INSERTED.FactorID
                    VALUES (?, ?, ?, ?)
                    """,
                    (atid, year, factor_value, source),
                )
                row = cursor.fetchone()
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        factor.factor_id = row[0]
        factor.factor_value = factor_value
        self._record_audit(
            "CREATE_EMISSION_FACTOR",
            factor.factor_id,
            performed_by,
            {
                "activity_type_id": atid,
                "applicable_year": year,
                "factor_value": str(factor_value),
                "source": source,
            },
        )
        return factor

    def get_emission_factor_by_id(self, factor_id: int) -> EmissionFactor:
        fid = self._require_positive_int(factor_id, "Factor ID")
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT FactorID, ActivityTypeID, ApplicableYear, FactorValue, Source
                FROM dbo.EmissionFactor
                WHERE FactorID = ?
                """,
                (fid,),
            )
            row = cursor.fetchone()

        if row is None:
            raise EmissionFactorNotFoundException(
                f"EmissionFactor with ID {fid} not found."
            )
        return self._map_row(row)

    def get_emission_factor_by_type_and_year(
        self, activity_type_id: int, year: int
    ) -> EmissionFactor:
        """Enforce BR1: retrieve factor strictly for the exact activity year."""
        atid = self._require_positive_int(activity_type_id, "ActivityType ID")
        valid_year = self._validate_year(year)

        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT FactorID, ActivityTypeID, ApplicableYear, FactorValue, Source
                FROM dbo.EmissionFactor
                WHERE ActivityTypeID = ? AND ApplicableYear = ?
                """,
                (atid, valid_year),
            )
            row = cursor.fetchone()

        if row is None:
            raise InvalidEmissionFactorException(
                f"No emission factor configured for ActivityType ID {atid} in year {valid_year}."
            )
        return self._map_row(row)

    def get_all_emission_factors(self) -> list[EmissionFactor]:
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT FactorID, ActivityTypeID, ApplicableYear, FactorValue, Source
                FROM dbo.EmissionFactor
                ORDER BY ActivityTypeID ASC, ApplicableYear DESC
                """
            )
            rows = cursor.fetchall()
        return [self._map_row(row) for row in rows]

    def update_emission_factor(
        self, factor: EmissionFactor, performed_by: str = "system"
    ) -> EmissionFactor:
        fid = self._require_positive_int(factor.factor_id, "Factor ID")
        factor_value = self._require_decimal(factor.factor_value, "Factor value")
        source = self._require_non_empty(factor.source, "Source")

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    UPDATE dbo.EmissionFactor
                    SET FactorValue = ?, Source = ?
                    WHERE FactorID = ?
                    """,
                    (factor_value, source, fid),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise EmissionFactorNotFoundException(
                        f"EmissionFactor with ID {fid} not found."
                    )
                self.connection.commit()
            except EmissionFactorNotFoundException:
                raise
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "UPDATE_EMISSION_FACTOR",
            fid,
            performed_by,
            {"factor_value": str(factor_value), "source": source},
        )
        return self.get_emission_factor_by_id(fid)
