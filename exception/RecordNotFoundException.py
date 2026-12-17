from exception.CarbonTrackerException import CarbonTrackerException


class RecordNotFoundException(CarbonTrackerException):
    """Base exception raised when a requested record does not exist."""

    def __init__(self, message="Requested record was not found."):
        super().__init__(message)
