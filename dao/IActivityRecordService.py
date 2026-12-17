from abc import ABC, abstractmethod

from entity.ActivityRecord import ActivityRecord


class IActivityRecordService(ABC):
    """Service contract for ActivityRecord logging, lifecycle, verification, and reports."""

    @abstractmethod
    def log_activity_data(self, record: ActivityRecord) -> ActivityRecord:
        pass

    @abstractmethod
    def submit_activity_record(
        self, record_id: int, submitted_by: str
    ) -> ActivityRecord:
        pass

    @abstractmethod
    def verify_activity_record(
        self, record_id: int, verifier: str
    ) -> ActivityRecord:
        pass

    @abstractmethod
    def get_activity_record_by_id(self, record_id: int) -> ActivityRecord:
        pass

    @abstractmethod
    def get_all_activity_records(self, status_filter: str = None) -> list[ActivityRecord]:
        pass

    @abstractmethod
    def get_verified_record_for_report(self, record_id: int) -> ActivityRecord:
        pass

    @abstractmethod
    def get_emissions_per_facility_per_quarter(self) -> list[dict]:
        pass

    @abstractmethod
    def get_progress_against_targets(self) -> list[dict]:
        pass

    @abstractmethod
    def get_top_five_emission_sources(self) -> list[dict]:
        pass
