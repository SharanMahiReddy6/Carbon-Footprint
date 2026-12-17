from exception.CarbonTrackerException import CarbonTrackerException


class DatabaseConnectionException(CarbonTrackerException):
    """Raised when establishing or using a SQL Server or MongoDB connection fails."""

    def __init__(self, message="Error connecting to the database."):
        super().__init__(message)
