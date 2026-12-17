from exception.CarbonTrackerException import CarbonTrackerException


class InvalidTargetYearException(CarbonTrackerException):
    """Raised when BR3 is violated (baseline year must be earlier than target year)."""

    def __init__(
        self,
        message="Baseline year must be strictly earlier than the target year."
    ):
        super().__init__(message)
