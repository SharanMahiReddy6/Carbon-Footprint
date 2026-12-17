from datetime import date
from decimal import Decimal

from dao.BaseServiceImpl import BaseServiceImpl
from dao.IInitiativeService import IInitiativeService
from entity.Initiative import Initiative
from entity.InitiativeFacility import InitiativeFacility
from exception.FacilityNotFoundException import FacilityNotFoundException
from exception.InitiativeNotFoundException import InitiativeNotFoundException
from exception.ReductionTargetNotFoundException import ReductionTargetNotFoundException
from exception.ValidationException import ValidationException


class InitiativeServiceImpl(BaseServiceImpl, IInitiativeService):
    """SQL Server DAO implementation for Initiative and many-to-many Facility links."""

    VALID_STATUSES = ("Planned", "Active", "Completed", "Cancelled")

    @staticmethod
    def _map_row(row) -> Initiative:
        return Initiative(
            initiative_id=row[0],
            target_id=row[1],
            initiative_name=row[2],
            description=row[3] or "",
            start_date=row[4],
            end_date=row[5],
            estimated_annual_saving_co2e=Decimal(str(row[6])),
            budget=Decimal(str(row[7])),
            status=row[8],
        )

    def create_initiative_with_facilities(
        self,
        initiative: Initiative,
        facility_allocations: list[tuple[int, Decimal]],
        performed_by: str = "system",
    ) -> Initiative:
        """Create an Initiative and link multiple Facilities inside one SQL transaction."""
        name = self._require_non_empty(initiative.initiative_name, "Initiative name")
        description = (initiative.description or "").strip()
        start_date = self._parse_date(initiative.start_date, "Start date")
        end_date = (
            self._parse_date(initiative.end_date, "End date")
            if initiative.end_date is not None and str(initiative.end_date).strip() != ""
            else None
        )
        if end_date is not None and end_date < start_date:
            raise ValidationException("End date cannot be earlier than start date.")

        est_saving = self._require_decimal(
            initiative.estimated_annual_saving_co2e,
            "Estimated annual saving CO2e",
            allow_zero=True,
        )
        budget = self._require_decimal(
            initiative.budget, "Budget", allow_zero=True
        )
        status = self._require_non_empty(initiative.status or "Active", "Status")
        if status not in self.VALID_STATUSES:
            raise ValidationException(
                f"Invalid initiative status '{status}'. Must be one of: {', '.join(self.VALID_STATUSES)}."
            )

        target_id = (
            self._require_positive_int(initiative.target_id, "Target ID")
            if initiative.target_id is not None
            else None
        )

        if not facility_allocations:
            raise ValidationException(
                "At least one facility assignment is required for an initiative."
            )

        cleaned_allocations = []
        seen_facilities = set()
        for fid_raw, alloc_raw in facility_allocations:
            fid = self._require_positive_int(fid_raw, "Facility ID")
            if fid in seen_facilities:
                raise ValidationException(
                    f"Duplicate Facility ID {fid} in initiative assignment."
                )
            seen_facilities.add(fid)
            alloc = self._require_decimal(
                alloc_raw, "Allocated saving CO2e", allow_zero=True
            )
            cleaned_allocations.append((fid, alloc))

        with self._cursor() as cursor:
            try:
                if target_id is not None:
                    cursor.execute(
                        "SELECT TargetID FROM dbo.ReductionTarget WHERE TargetID = ?",
                        (target_id,),
                    )
                    if cursor.fetchone() is None:
                        raise ReductionTargetNotFoundException(
                            f"ReductionTarget with ID {target_id} not found."
                        )

                for fid, _ in cleaned_allocations:
                    cursor.execute(
                        "SELECT FacilityID FROM dbo.Facility WHERE FacilityID = ?",
                        (fid,),
                    )
                    if cursor.fetchone() is None:
                        raise FacilityNotFoundException(
                            f"Facility with ID {fid} not found."
                        )

                # Multi-table atomic transaction: Initiative + InitiativeFacility
                cursor.execute(
                    """
                    INSERT INTO dbo.Initiative
                    (TargetID, InitiativeName, Description, StartDate, EndDate,
                     EstimatedAnnualSavingCO2e, Budget, Status)
                    OUTPUT INSERTED.InitiativeID
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        target_id,
                        name,
                        description,
                        start_date,
                        end_date,
                        est_saving,
                        budget,
                        status,
                    ),
                )
                initiative_id = cursor.fetchone()[0]

                for fid, alloc in cleaned_allocations:
                    cursor.execute(
                        """
                        INSERT INTO dbo.InitiativeFacility
                        (InitiativeID, FacilityID, AssignedDate, AllocatedSavingCO2e)
                        VALUES (?, ?, ?, ?)
                        """,
                        (initiative_id, fid, date.today(), alloc),
                    )

                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        initiative.initiative_id = initiative_id
        initiative.start_date = start_date
        initiative.end_date = end_date
        initiative.estimated_annual_saving_co2e = est_saving
        initiative.budget = budget
        self._record_audit(
            "CREATE_INITIATIVE",
            initiative_id,
            performed_by,
            {
                "initiative_name": name,
                "facility_ids": [fid for fid, _ in cleaned_allocations],
                "budget": str(budget),
                "estimated_annual_saving_co2e": str(est_saving),
            },
        )
        return initiative

    def assign_facility_to_initiative(
        self,
        initiative_id: int,
        facility_id: int,
        allocated_saving_co2e: Decimal,
        performed_by: str = "system",
    ) -> InitiativeFacility:
        iid = self._require_positive_int(initiative_id, "Initiative ID")
        fid = self._require_positive_int(facility_id, "Facility ID")
        alloc = self._require_decimal(
            allocated_saving_co2e, "Allocated saving CO2e", allow_zero=True
        )
        assigned_date = date.today()

        with self._cursor() as cursor:
            try:
                cursor.execute(
                    "SELECT InitiativeID FROM dbo.Initiative WHERE InitiativeID = ?",
                    (iid,),
                )
                if cursor.fetchone() is None:
                    raise InitiativeNotFoundException(
                        f"Initiative with ID {iid} not found."
                    )

                cursor.execute(
                    "SELECT FacilityID FROM dbo.Facility WHERE FacilityID = ?",
                    (fid,),
                )
                if cursor.fetchone() is None:
                    raise FacilityNotFoundException(
                        f"Facility with ID {fid} not found."
                    )

                cursor.execute(
                    """
                    INSERT INTO dbo.InitiativeFacility
                    (InitiativeID, FacilityID, AssignedDate, AllocatedSavingCO2e)
                    VALUES (?, ?, ?, ?)
                    """,
                    (iid, fid, assigned_date, alloc),
                )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        self._record_audit(
            "ASSIGN_INITIATIVE_FACILITY",
            iid,
            performed_by,
            {"facility_id": fid, "allocated_saving_co2e": str(alloc)},
        )
        return InitiativeFacility(
            initiative_id=iid,
            facility_id=fid,
            assigned_date=assigned_date,
            allocated_saving_co2e=alloc,
        )

    def get_initiative_by_id(self, initiative_id: int) -> Initiative:
        iid = self._require_positive_int(initiative_id, "Initiative ID")
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT InitiativeID, TargetID, InitiativeName, Description,
                       StartDate, EndDate, EstimatedAnnualSavingCO2e, Budget, Status
                FROM dbo.Initiative
                WHERE InitiativeID = ?
                """,
                (iid,),
            )
            row = cursor.fetchone()

        if row is None:
            raise InitiativeNotFoundException(
                f"Initiative with ID {iid} not found."
            )
        return self._map_row(row)

    def get_all_initiatives(self) -> list[Initiative]:
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT InitiativeID, TargetID, InitiativeName, Description,
                       StartDate, EndDate, EstimatedAnnualSavingCO2e, Budget, Status
                FROM dbo.Initiative
                ORDER BY InitiativeID ASC
                """
            )
            rows = cursor.fetchall()
        return [self._map_row(row) for row in rows]

    def get_facilities_for_initiative(self, initiative_id: int) -> list[dict]:
        iid = self._require_positive_int(initiative_id, "Initiative ID")
        self.get_initiative_by_id(iid)
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT inf.FacilityID, f.FacilityName, f.Location,
                       inf.AssignedDate, inf.AllocatedSavingCO2e
                FROM dbo.InitiativeFacility inf
                INNER JOIN dbo.Facility f ON inf.FacilityID = f.FacilityID
                WHERE inf.InitiativeID = ?
                ORDER BY inf.FacilityID ASC
                """,
                (iid,),
            )
            rows = cursor.fetchall()

        return [
            {
                "facility_id": row[0],
                "facility_name": row[1],
                "location": row[2],
                "assigned_date": row[3],
                "allocated_saving_co2e": Decimal(str(row[4])),
            }
            for row in rows
        ]

    def estimate_initiative_saving(self, initiative_id: int) -> dict:
        """Section 4.8 Optional Extra: Estimate total CO2e saving and cost efficiency."""
        initiative = self.get_initiative_by_id(initiative_id)
        facilities = self.get_facilities_for_initiative(initiative_id)

        allocated_total = sum(
            (item["allocated_saving_co2e"] for item in facilities),
            Decimal("0"),
        )
        annual_base = (
            allocated_total
            if allocated_total > Decimal("0")
            else initiative.estimated_annual_saving_co2e
        )

        if initiative.start_date and initiative.end_date:
            start = self._parse_date(initiative.start_date, "Start date")
            end = self._parse_date(initiative.end_date, "End date")
            days = max((end - start).days, 1)
            duration_years = (Decimal(days) / Decimal("365")).quantize(
                Decimal("0.01")
            )
        else:
            duration_years = Decimal("1.00")

        projected_total_saving = (annual_base * duration_years).quantize(
            Decimal("0.0001")
        )
        cost_per_kg = (
            (initiative.budget / projected_total_saving).quantize(Decimal("0.01"))
            if projected_total_saving > Decimal("0")
            else Decimal("0.00")
        )

        return {
            "initiative_id": initiative.initiative_id,
            "initiative_name": initiative.initiative_name,
            "facility_count": len(facilities),
            "annual_allocated_saving_co2e": annual_base.quantize(Decimal("0.0001")),
            "duration_years": duration_years,
            "projected_total_saving_co2e": projected_total_saving,
            "budget": initiative.budget,
            "cost_per_kg_co2e_saved": cost_per_kg,
        }
