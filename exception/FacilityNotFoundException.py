from exception.RecordNotFoundException import RecordNotFoundException


class FacilityNotFoundException(RecordNotFoundException):
    """Raised when a facility record cannot be found."""

    def __init__(self, message="Facility not found."):
        super().__init__(message)
