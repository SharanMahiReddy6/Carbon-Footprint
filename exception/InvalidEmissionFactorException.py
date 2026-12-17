from exception.CarbonTrackerException import CarbonTrackerException


class InvalidEmissionFactorException(CarbonTrackerException):
    """Raised when BR1 is violated (no valid emission factor for the activity year)."""

    def __init__(
        self,
        message="No valid emission factor found for the specified activity type and year."
    ):
        super().__init__(message)
