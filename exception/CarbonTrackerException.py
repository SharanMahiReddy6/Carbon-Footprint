class CarbonTrackerException(Exception):
    """Base exception for the Carbon Footprint and ESG Reporting Tracker."""

    def __init__(self, message="An unexpected error occurred in Carbon Tracker."):
        self.message = message
        super().__init__(self.message)
