from abc import ABC, abstractmethod

from entity.ActivityType import ActivityType


class IActivityTypeService(ABC):
    """Service contract for ActivityType management (FR1)."""

    @abstractmethod
    def add_activity_type(
        self, activity_type: ActivityType, performed_by: str = "system"
    ) -> ActivityType:
        pass

    @abstractmethod
    def get_activity_type_by_id(self, activity_type_id: int) -> ActivityType:
        pass

    @abstractmethod
    def get_all_activity_types(self) -> list[ActivityType]:
        pass

    @abstractmethod
    def update_activity_type(
        self, activity_type: ActivityType, performed_by: str = "system"
    ) -> ActivityType:
        pass

    @abstractmethod
    def delete_activity_type(
        self, activity_type_id: int, performed_by: str = "system"
    ) -> bool:
        pass
