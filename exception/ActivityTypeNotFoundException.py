from exception.RecordNotFoundException import RecordNotFoundException


class ActivityTypeNotFoundException(RecordNotFoundException):
    """Raised when an activity type record cannot be found."""

    def __init__(self, message="Activity type not found."):
        super().__init__(message)
