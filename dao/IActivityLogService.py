from abc import ABC, abstractmethod


class IActivityLogService(ABC):
    """Service contract for MongoDB activity log operations."""

    @abstractmethod
    def log_activity(
        self,
        operation_name: str,
        related_record_id,
        performed_by: str,
        details: dict = None,
    ):
        pass

    @abstractmethod
    def get_all_logs(self, limit: int = 50) -> list[dict]:
        pass

    @abstractmethod
    def find_logs_by_record_id(self, related_record_id) -> list[dict]:
        pass

    @abstractmethod
    def find_logs_by_date_range(self, start_date, end_date) -> list[dict]:
        pass

    @abstractmethod
    def count_operations_by_type(self) -> list[dict]:
        pass
