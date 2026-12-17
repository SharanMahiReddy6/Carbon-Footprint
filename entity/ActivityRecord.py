from decimal import Decimal


class ActivityRecord:
    """Entity representing a logged activity and its calculated CO2e emissions."""

    def __init__(
        self,
        record_id=None,
        facility_id=None,
        activity_type_id=None,
        factor_id=None,
        activity_date=None,
        activity_year=0,
        quantity=Decimal("0"),
        co2e_amount=Decimal("0"),
        status="Draft",
        entered_by="",
        verified_by=None,
        verified_at=None,
        notes="",
        created_at=None,
    ):
        self._record_id = record_id
        self._facility_id = facility_id
        self._activity_type_id = activity_type_id
        self._factor_id = factor_id
        self._activity_date = activity_date
        self._activity_year = activity_year
        self._quantity = (
            quantity if isinstance(quantity, Decimal) else Decimal(str(quantity))
        )
        self._co2e_amount = (
            co2e_amount
            if isinstance(co2e_amount, Decimal)
            else Decimal(str(co2e_amount))
        )
        self._status = status
        self._entered_by = entered_by
        self._verified_by = verified_by
        self._verified_at = verified_at
        self._notes = notes
        self._created_at = created_at

    @property
    def record_id(self):
        return self._record_id

    @record_id.setter
    def record_id(self, value):
        self._record_id = value

    @property
    def facility_id(self):
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value):
        self._facility_id = value

    @property
    def activity_type_id(self):
        return self._activity_type_id

    @activity_type_id.setter
    def activity_type_id(self, value):
        self._activity_type_id = value

    @property
    def factor_id(self):
        return self._factor_id

    @factor_id.setter
    def factor_id(self, value):
        self._factor_id = value

    @property
    def activity_date(self):
        return self._activity_date

    @activity_date.setter
    def activity_date(self, value):
        self._activity_date = value

    @property
    def activity_year(self):
        return self._activity_year

    @activity_year.setter
    def activity_year(self, value):
        self._activity_year = value

    @property
    def quantity(self):
        return self._quantity

    @quantity.setter
    def quantity(self, value):
        self._quantity = value if isinstance(value, Decimal) else Decimal(str(value))

    @property
    def co2e_amount(self):
        return self._co2e_amount

    @co2e_amount.setter
    def co2e_amount(self, value):
        self._co2e_amount = (
            value if isinstance(value, Decimal) else Decimal(str(value))
        )

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = value

    @property
    def entered_by(self):
        return self._entered_by

    @entered_by.setter
    def entered_by(self, value):
        self._entered_by = value

    @property
    def verified_by(self):
        return self._verified_by

    @verified_by.setter
    def verified_by(self, value):
        self._verified_by = value

    @property
    def verified_at(self):
        return self._verified_at

    @verified_at.setter
    def verified_at(self, value):
        self._verified_at = value

    @property
    def notes(self):
        return self._notes

    @notes.setter
    def notes(self, value):
        self._notes = value

    @property
    def created_at(self):
        return self._created_at

    @created_at.setter
    def created_at(self, value):
        self._created_at = value

    def __str__(self):
        return (
            f"Record ID: {self._record_id}, "
            f"Facility ID: {self._facility_id}, "
            f"ActivityType ID: {self._activity_type_id}, "
            f"Date: {self._activity_date}, "
            f"Quantity: {self._quantity}, "
            f"CO2e: {self._co2e_amount}, "
            f"Status: {self._status}, "
            f"Entered By: {self._entered_by}, "
            f"Verified By: {self._verified_by}"
        )
