from decimal import Decimal


class InitiativeFacility:
    """Junction entity linking an Initiative to a Facility (many-to-many)."""

    def __init__(
        self,
        initiative_id=None,
        facility_id=None,
        assigned_date=None,
        allocated_saving_co2e=Decimal("0"),
    ):
        self._initiative_id = initiative_id
        self._facility_id = facility_id
        self._assigned_date = assigned_date
        self._allocated_saving_co2e = (
            allocated_saving_co2e
            if isinstance(allocated_saving_co2e, Decimal)
            else Decimal(str(allocated_saving_co2e))
        )

    @property
    def initiative_id(self):
        return self._initiative_id

    @initiative_id.setter
    def initiative_id(self, value):
        self._initiative_id = value

    @property
    def facility_id(self):
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value):
        self._facility_id = value

    @property
    def assigned_date(self):
        return self._assigned_date

    @assigned_date.setter
    def assigned_date(self, value):
        self._assigned_date = value

    @property
    def allocated_saving_co2e(self):
        return self._allocated_saving_co2e

    @allocated_saving_co2e.setter
    def allocated_saving_co2e(self, value):
        self._allocated_saving_co2e = (
            value if isinstance(value, Decimal) else Decimal(str(value))
        )

    def __str__(self):
        return (
            f"Initiative ID: {self._initiative_id}, "
            f"Facility ID: {self._facility_id}, "
            f"Assigned Date: {self._assigned_date}, "
            f"Allocated Saving: {self._allocated_saving_co2e} kg CO2e"
        )
