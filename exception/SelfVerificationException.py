from exception.CarbonTrackerException import CarbonTrackerException


class SelfVerificationException(CarbonTrackerException):
    """Raised when BR4 or lifecycle rules are violated during verification."""

    def __init__(
        self,
        message="The person who entered a record cannot verify it."
    ):
        super().__init__(message)
