from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from dao.ActivityLogServiceImpl import ActivityLogServiceImpl
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.ValidationException import ValidationException
from util.DBConnUtil import DBConnUtil


class BaseServiceImpl:
    """Shared connection, cursor, validation, and audit helpers for SQL DAOs."""

    def __init__(self, connection=None, activity_log_service=None):
        self.connection = (
            connection if connection is not None else DBConnUtil.get_connection()
        )
        self.activity_log_service = (
            activity_log_service
            if activity_log_service is not None
            else ActivityLogServiceImpl()
        )

    @contextmanager
    def _cursor(self):
        cursor = self.connection.cursor()
        try:
            yield cursor
        finally:
            try:
                cursor.close()
            except Exception:
                pass

    def _record_audit(
        self, operation_name: str, related_record_id, performed_by: str, details=None
    ):
        """Log successful SQL business operations to MongoDB without breaking SQL flow."""
        if self.activity_log_service is None:
            return
        try:
            self.activity_log_service.log_activity(
                operation_name=operation_name,
                related_record_id=related_record_id,
                performed_by=performed_by or "system",
                details=details or {},
            )
        except DatabaseConnectionException as ex:
            print(f"[Audit Warning] Activity log skipped: {ex}")

    @staticmethod
    def _require_non_empty(value, field_name: str) -> str:
        if value is None or not str(value).strip():
            raise ValidationException(f"{field_name} cannot be empty.")
        return str(value).strip()

    @staticmethod
    def _require_positive_int(value, field_name: str) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError) as ex:
            raise ValidationException(
                f"{field_name} must be a valid integer."
            ) from ex
        if parsed <= 0:
            raise ValidationException(f"{field_name} must be greater than zero.")
        return parsed

    @staticmethod
    def _require_decimal(value, field_name: str, allow_zero: bool = False) -> Decimal:
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValidationException(f"{field_name} cannot be empty.")
        try:
            dec = value if isinstance(value, Decimal) else Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as ex:
            raise ValidationException(
                f"{field_name} must be a valid decimal number."
            ) from ex
        if not dec.is_finite():
            raise ValidationException(f"{field_name} must be a finite number.")
        if allow_zero:
            if dec < 0:
                raise ValidationException(f"{field_name} cannot be negative.")
        else:
            if dec <= 0:
                raise ValidationException(f"{field_name} must be greater than zero.")
        return dec

    @staticmethod
    def _parse_date(value, field_name: str) -> date:
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            text = value.strip()
            if not text:
                raise ValidationException(f"{field_name} cannot be empty.")
            try:
                return datetime.strptime(text, "%Y-%m-%d").date()
            except ValueError as ex:
                raise ValidationException(
                    f"{field_name} must be in YYYY-MM-DD format."
                ) from ex
        raise ValidationException(f"{field_name} must be a valid date.")
