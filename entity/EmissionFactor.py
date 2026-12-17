from decimal import Decimal


class EmissionFactor:
    """Entity representing an annual CO2e emission factor for an activity type."""

    def __init__(
        self,
        factor_id=None,
        activity_type_id=None,
        applicable_year=0,
        factor_value=Decimal("0"),
        source="",
    ):
        self._factor_id = factor_id
        self._activity_type_id = activity_type_id
        self._applicable_year = applicable_year
        self._factor_value = (
            factor_value
            if isinstance(factor_value, Decimal)
            else Decimal(str(factor_value))
        )
        self._source = source

    @property
    def factor_id(self):
        return self._factor_id

    @factor_id.setter
    def factor_id(self, value):
        self._factor_id = value

    @property
    def activity_type_id(self):
        return self._activity_type_id

    @activity_type_id.setter
    def activity_type_id(self, value):
        self._activity_type_id = value

    @property
    def applicable_year(self):
        return self._applicable_year

    @applicable_year.setter
    def applicable_year(self, value):
        self._applicable_year = value

    @property
    def factor_value(self):
        return self._factor_value

    @factor_value.setter
    def factor_value(self, value):
        self._factor_value = (
            value if isinstance(value, Decimal) else Decimal(str(value))
        )

    @property
    def source(self):
        return self._source

    @source.setter
    def source(self, value):
        self._source = value

    def __str__(self):
        return (
            f"Factor ID: {self._factor_id}, "
            f"ActivityType ID: {self._activity_type_id}, "
            f"Year: {self._applicable_year}, "
            f"Factor Value: {self._factor_value}, "
            f"Source: {self._source}"
        )
