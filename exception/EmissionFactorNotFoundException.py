from exception.RecordNotFoundException import RecordNotFoundException


class EmissionFactorNotFoundException(RecordNotFoundException):
    """Raised when an emission factor record cannot be found."""

    def __init__(self, message="Emission factor not found."):
        super().__init__(message)
