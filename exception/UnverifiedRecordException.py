from exception.CarbonTrackerException import CarbonTrackerException


class UnverifiedRecordException(CarbonTrackerException):
    """Raised when BR2 is violated (unverified entry cannot be included in verified reports)."""

    def __init__(
        self,
        message="Only verified activity records are permitted in reports."
    ):
        super().__init__(message)
