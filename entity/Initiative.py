from decimal import Decimal


class Initiative:
    """Entity representing a sustainability reduction initiative."""

    def __init__(
        self,
        initiative_id=None,
        target_id=None,
        initiative_name="",
        description="",
        start_date=None,
        end_date=None,
        estimated_annual_saving_co2e=Decimal("0"),
        budget=Decimal("0"),
        status="Active",
    ):
        self._initiative_id = initiative_id
        self._target_id = target_id
        self._initiative_name = initiative_name
        self._description = description
        self._start_date = start_date
        self._end_date = end_date
        self._estimated_annual_saving_co2e = (
            estimated_annual_saving_co2e
            if isinstance(estimated_annual_saving_co2e, Decimal)
            else Decimal(str(estimated_annual_saving_co2e))
        )
        self._budget = budget if isinstance(budget, Decimal) else Decimal(str(budget))
        self._status = status

    @property
    def initiative_id(self):
        return self._initiative_id

    @initiative_id.setter
    def initiative_id(self, value):
        self._initiative_id = value

    @property
    def target_id(self):
        return self._target_id

    @target_id.setter
    def target_id(self, value):
        self._target_id = value

    @property
    def initiative_name(self):
        return self._initiative_name

    @initiative_name.setter
    def initiative_name(self, value):
        self._initiative_name = value

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = value

    @property
    def start_date(self):
        return self._start_date

    @start_date.setter
    def start_date(self, value):
        self._start_date = value

    @property
    def end_date(self):
        return self._end_date

    @end_date.setter
    def end_date(self, value):
        self._end_date = value

    @property
    def estimated_annual_saving_co2e(self):
        return self._estimated_annual_saving_co2e

    @estimated_annual_saving_co2e.setter
    def estimated_annual_saving_co2e(self, value):
        self._estimated_annual_saving_co2e = (
            value if isinstance(value, Decimal) else Decimal(str(value))
        )

    @property
    def budget(self):
        return self._budget

    @budget.setter
    def budget(self, value):
        self._budget = value if isinstance(value, Decimal) else Decimal(str(value))

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = value

    def __str__(self):
        return (
            f"Initiative ID: {self._initiative_id}, "
            f"Name: {self._initiative_name}, "
            f"Target ID: {self._target_id}, "
            f"Est. Annual Saving: {self._estimated_annual_saving_co2e} kg CO2e, "
            f"Budget: {self._budget}, "
            f"Status: {self._status}"
        )
