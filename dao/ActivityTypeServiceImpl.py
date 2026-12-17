from dao.BaseServiceImpl import BaseServiceImpl
from dao.IActivityTypeService import IActivityTypeService
from entity.ActivityType import ActivityType
from exception.ActivityTypeNotFoundException import ActivityTypeNotFoundException
from exception.ValidationException import ValidationException


class ActivityTypeServiceImpl(BaseServiceImpl, IActivityTypeService):
    """SQL Server DAO implementation for ActivityType operations."""

    VALID_SCOPES = ("Scope 1", "Scope 2", "Scope 3")

    @staticmethod
    def _map_row(row) -> ActivityType:
        return ActivityType(
            activity_type_id=row[0],
            type_name=row[1],
            unit=row[2],
            scope=row[3],
            description=row[4] or "",
        )

    def _validate_scope(self, scope: str) -> str:
        cleaned = self._require_non_empty(scope, "Scope")
        if cleaned not in self.VALID_SCOPES:
            raise ValidationException(
                f"Invalid scope '{cleaned}'. Must be one of: {', '.join(self.VALID_SCOPES)}."
            )
        return cleaned

    def add_activity_type(
        self, activity_type: ActivityType, performed_by: str = "system"
    ) -> ActivityType:
        type_name = self._require_non_empty(activity_type.type_name, "Type name")
        unit = self._require_non_empty(activity_type.unit, "Unit")
        scope = self._validate_scope(activity_type.scope)
        description = (activity_type.description or "").strip()

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    INSERT INTO dbo.ActivityType (TypeName, Unit, Scope, Description)
                    OUTPUT INSERTED.ActivityTypeID
                    VALUES (?, ?, ?, ?)
                    """,
                    (type_name, unit, scope, description),
                )
                row = cursor.fetchone()
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        activity_type.activity_type_id = row[0]
        self._record_audit(
            "CREATE_ACTIVITY_TYPE",
            activity_type.activity_type_id,
            performed_by,
            {"type_name": type_name, "unit": unit, "scope": scope},
        )
        return activity_type

    def get_activity_type_by_id(self, activity_type_id: int) -> ActivityType:
        atid = self._require_positive_int(activity_type_id, "ActivityType ID")
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT ActivityTypeID, TypeName, Unit, Scope, Description
                FROM dbo.ActivityType
                WHERE ActivityTypeID = ?
                """,
                (atid,),
            )
            row = cursor.fetchone()

        if row is None:
            raise ActivityTypeNotFoundException(
                f"ActivityType with ID {atid} not found."
            )
        return self._map_row(row)

    def get_all_activity_types(self) -> list[ActivityType]:
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT ActivityTypeID, TypeName, Unit, Scope, Description
                FROM dbo.ActivityType
                ORDER BY ActivityTypeID ASC
                """
            )
            rows = cursor.fetchall()
        return [self._map_row(row) for row in rows]

    def update_activity_type(
        self, activity_type: ActivityType, performed_by: str = "system"
    ) -> ActivityType:
        atid = self._require_positive_int(
            activity_type.activity_type_id, "ActivityType ID"
        )
        type_name = self._require_non_empty(activity_type.type_name, "Type name")
        unit = self._require_non_empty(activity_type.unit, "Unit")
        scope = self._validate_scope(activity_type.scope)
        description = (activity_type.description or "").strip()

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    UPDATE dbo.ActivityType
                    SET TypeName = ?, Unit = ?, Scope = ?, Description = ?
                    WHERE ActivityTypeID = ?
                    """,
                    (type_name, unit, scope, description, atid),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise ActivityTypeNotFoundException(
                        f"ActivityType with ID {atid} not found."
                    )
                self.connection.commit()
            except ActivityTypeNotFoundException:
                raise
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "UPDATE_ACTIVITY_TYPE",
            atid,
            performed_by,
            {"type_name": type_name, "unit": unit, "scope": scope},
        )
        return self.get_activity_type_by_id(atid)

    def delete_activity_type(
        self, activity_type_id: int, performed_by: str = "system"
    ) -> bool:
        atid = self._require_positive_int(activity_type_id, "ActivityType ID")
        with self._cursor() as cursor:
            try:
                cursor.execute(
                    "DELETE FROM dbo.ActivityType WHERE ActivityTypeID = ?",
                    (atid,),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise ActivityTypeNotFoundException(
                        f"ActivityType with ID {atid} not found."
                    )
                self.connection.commit()
            except ActivityTypeNotFoundException:
                raise
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "DELETE_ACTIVITY_TYPE", atid, performed_by, {"activity_type_id": atid}
        )
        return True
