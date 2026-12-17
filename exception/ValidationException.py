from exception.CarbonTrackerException import CarbonTrackerException


class ValidationException(CarbonTrackerException):
    """Raised when user or domain input fails validation."""

    def __init__(self, message="Invalid input provided."):
        super().__init__(message)
