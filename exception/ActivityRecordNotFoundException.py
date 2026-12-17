from exception.RecordNotFoundException import RecordNotFoundException


class ActivityRecordNotFoundException(RecordNotFoundException):
    """Raised when an activity record cannot be found."""

    def __init__(self, message="Activity record not found."):
        super().__init__(message)
