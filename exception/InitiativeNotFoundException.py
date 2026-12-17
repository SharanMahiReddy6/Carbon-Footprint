from exception.RecordNotFoundException import RecordNotFoundException


class InitiativeNotFoundException(RecordNotFoundException):
    """Raised when an initiative record cannot be found."""

    def __init__(self, message="Initiative not found."):
        super().__init__(message)
