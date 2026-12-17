class Facility:
    """Entity representing a company facility (office, plant, warehouse, etc.)."""

    def __init__(
        self,
        facility_id=None,
        facility_name="",
        location="",
        facility_type="",
        created_at=None,
    ):
        self._facility_id = facility_id
        self._facility_name = facility_name
        self._location = location
        self._facility_type = facility_type
        self._created_at = created_at

    @property
    def facility_id(self):
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value):
        self._facility_id = value

    @property
    def facility_name(self):
        return self._facility_name

    @facility_name.setter
    def facility_name(self, value):
        self._facility_name = value

    @property
    def location(self):
        return self._location

    @location.setter
    def location(self, value):
        self._location = value

    @property
    def facility_type(self):
        return self._facility_type

    @facility_type.setter
    def facility_type(self, value):
        self._facility_type = value

    @property
    def created_at(self):
        return self._created_at

    @created_at.setter
    def created_at(self, value):
        self._created_at = value

    def __str__(self):
        return (
            f"Facility ID: {self._facility_id}, "
            f"Name: {self._facility_name}, "
            f"Location: {self._location}, "
            f"Type: {self._facility_type}"
        )
