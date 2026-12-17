class ActivityType:
    """Entity representing an emission activity category (e.g., Electricity, Diesel)."""

    def __init__(
        self,
        activity_type_id=None,
        type_name="",
        unit="",
        scope="",
        description="",
    ):
        self._activity_type_id = activity_type_id
        self._type_name = type_name
        self._unit = unit
        self._scope = scope
        self._description = description

    @property
    def activity_type_id(self):
        return self._activity_type_id

    @activity_type_id.setter
    def activity_type_id(self, value):
        self._activity_type_id = value

    @property
    def type_name(self):
        return self._type_name

    @type_name.setter
    def type_name(self, value):
        self._type_name = value

    @property
    def unit(self):
        return self._unit

    @unit.setter
    def unit(self, value):
        self._unit = value

    @property
    def scope(self):
        return self._scope

    @scope.setter
    def scope(self, value):
        self._scope = value

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = value

    def __str__(self):
        return (
            f"ActivityType ID: {self._activity_type_id}, "
            f"Name: {self._type_name}, "
            f"Unit: {self._unit}, "
            f"Scope: {self._scope}"
        )
