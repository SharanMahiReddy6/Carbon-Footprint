from abc import ABC, abstractmethod

from entity.Facility import Facility


class IFacilityService(ABC):
    """Service contract for Facility management (FR1)."""

    @abstractmethod
    def add_facility(self, facility: Facility, performed_by: str = "system") -> Facility:
        pass

    @abstractmethod
    def get_facility_by_id(self, facility_id: int) -> Facility:
        pass

    @abstractmethod
    def get_all_facilities(self) -> list[Facility]:
        pass

    @abstractmethod
    def update_facility(
        self, facility: Facility, performed_by: str = "system"
    ) -> Facility:
        pass

    @abstractmethod
    def delete_facility(self, facility_id: int, performed_by: str = "system") -> bool:
        pass
