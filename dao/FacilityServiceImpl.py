from dao.BaseServiceImpl import BaseServiceImpl
from dao.IFacilityService import IFacilityService
from entity.Facility import Facility
from exception.FacilityNotFoundException import FacilityNotFoundException


class FacilityServiceImpl(BaseServiceImpl, IFacilityService):
    """SQL Server DAO implementation for Facility operations."""

    @staticmethod
    def _map_row(row) -> Facility:
        return Facility(
            facility_id=row[0],
            facility_name=row[1],
            location=row[2],
            facility_type=row[3],
            created_at=row[4],
        )

    def add_facility(self, facility: Facility, performed_by: str = "system") -> Facility:
        name = self._require_non_empty(facility.facility_name, "Facility name")
        location = self._require_non_empty(facility.location, "Location")
        facility_type = self._require_non_empty(
            facility.facility_type, "Facility type"
        )

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    INSERT INTO dbo.Facility (FacilityName, Location, FacilityType)
                    OUTPUT INSERTED.FacilityID, INSERTED.CreatedAt
                    VALUES (?, ?, ?)
                    """,
                    (name, location, facility_type),
                )
                row = cursor.fetchone()
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        facility.facility_id = row[0]
        facility.created_at = row[1]
        self._record_audit(
            "CREATE_FACILITY",
            facility.facility_id,
            performed_by,
            {"facility_name": name, "location": location, "facility_type": facility_type},
        )
        return facility

    def get_facility_by_id(self, facility_id: int) -> Facility:
        fid = self._require_positive_int(facility_id, "Facility ID")
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT FacilityID, FacilityName, Location, FacilityType, CreatedAt
                FROM dbo.Facility
                WHERE FacilityID = ?
                """,
                (fid,),
            )
            row = cursor.fetchone()

        if row is None:
            raise FacilityNotFoundException(f"Facility with ID {fid} not found.")
        return self._map_row(row)

    def get_all_facilities(self) -> list[Facility]:
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT FacilityID, FacilityName, Location, FacilityType, CreatedAt
                FROM dbo.Facility
                ORDER BY FacilityID ASC
                """
            )
            rows = cursor.fetchall()
        return [self._map_row(row) for row in rows]

    def update_facility(
        self, facility: Facility, performed_by: str = "system"
    ) -> Facility:
        fid = self._require_positive_int(facility.facility_id, "Facility ID")
        name = self._require_non_empty(facility.facility_name, "Facility name")
        location = self._require_non_empty(facility.location, "Location")
        facility_type = self._require_non_empty(
            facility.facility_type, "Facility type"
        )

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    """
                    UPDATE dbo.Facility
                    SET FacilityName = ?, Location = ?, FacilityType = ?
                    WHERE FacilityID = ?
                    """,
                    (name, location, facility_type, fid),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise FacilityNotFoundException(
                        f"Facility with ID {fid} not found."
                    )
                self.connection.commit()
            except FacilityNotFoundException:
                raise
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "UPDATE_FACILITY",
            fid,
            performed_by,
            {"facility_name": name, "location": location, "facility_type": facility_type},
        )
        return self.get_facility_by_id(fid)

    def delete_facility(self, facility_id: int, performed_by: str = "system") -> bool:
        fid = self._require_positive_int(facility_id, "Facility ID")
        with self._cursor() as cursor:
            try:
                cursor.execute(
                    "DELETE FROM dbo.Facility WHERE FacilityID = ?",
                    (fid,),
                )
                if cursor.rowcount == 0:
                    self.connection.rollback()
                    raise FacilityNotFoundException(
                        f"Facility with ID {fid} not found."
                    )
                self.connection.commit()
            except FacilityNotFoundException:
                raise
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit("DELETE_FACILITY", fid, performed_by, {"facility_id": fid})
        return True
