from exception.RecordNotFoundException import RecordNotFoundException


class ReductionTargetNotFoundException(RecordNotFoundException):
    """Raised when a reduction target record cannot be found."""

    def __init__(self, message="Reduction target not found."):
        super().__init__(message)
