from decimal import Decimal


class ReductionTarget:
    """Entity representing an emissions reduction target for a facility."""

    def __init__(
        self,
        target_id=None,
        facility_id=None,
        target_name="",
        baseline_year=0,
        target_year=0,
        baseline_co2e=Decimal("0"),
        target_reduction_pct=Decimal("0"),
        target_co2e=Decimal("0"),
        status="Active",
    ):
        self._target_id = target_id
        self._facility_id = facility_id
        self._target_name = target_name
        self._baseline_year = baseline_year
        self._target_year = target_year
        self._baseline_co2e = (
            baseline_co2e
            if isinstance(baseline_co2e, Decimal)
            else Decimal(str(baseline_co2e))
        )
        self._target_reduction_pct = (
            target_reduction_pct
            if isinstance(target_reduction_pct, Decimal)
            else Decimal(str(target_reduction_pct))
        )
        self._target_co2e = (
            target_co2e
            if isinstance(target_co2e, Decimal)
            else Decimal(str(target_co2e))
        )
        self._status = status

    @property
    def target_id(self):
        return self._target_id

    @target_id.setter
    def target_id(self, value):
        self._target_id = value

    @property
    def facility_id(self):
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value):
        self._facility_id = value

    @property
    def target_name(self):
        return self._target_name

    @target_name.setter
    def target_name(self, value):
        self._target_name = value

    @property
    def baseline_year(self):
        return self._baseline_year

    @baseline_year.setter
    def baseline_year(self, value):
        self._baseline_year = value

    @property
    def target_year(self):
        return self._target_year

    @target_year.setter
    def target_year(self, value):
        self._target_year = value

    @property
    def baseline_co2e(self):
        return self._baseline_co2e

    @baseline_co2e.setter
    def baseline_co2e(self, value):
        self._baseline_co2e = (
            value if isinstance(value, Decimal) else Decimal(str(value))
        )

    @property
    def target_reduction_pct(self):
        return self._target_reduction_pct

    @target_reduction_pct.setter
    def target_reduction_pct(self, value):
        self._target_reduction_pct = (
            value if isinstance(value, Decimal) else Decimal(str(value))
        )

    @property
    def target_co2e(self):
        return self._target_co2e

    @target_co2e.setter
    def target_co2e(self, value):
        self._target_co2e = (
            value if isinstance(value, Decimal) else Decimal(str(value))
        )

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = value

    def __str__(self):
        return (
            f"Target ID: {self._target_id}, "
            f"Facility ID: {self._facility_id}, "
            f"Name: {self._target_name}, "
            f"Baseline ({self._baseline_year}): {self._baseline_co2e}, "
            f"Target ({self._target_year}): {self._target_co2e} "
            f"(-{self._target_reduction_pct}%), "
            f"Status: {self._status}"
        )
