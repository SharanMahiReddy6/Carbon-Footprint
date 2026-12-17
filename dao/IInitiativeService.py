from abc import ABC, abstractmethod
from decimal import Decimal

from entity.Initiative import Initiative
from entity.InitiativeFacility import InitiativeFacility


class IInitiativeService(ABC):
    """Service contract for Initiative and InitiativeFacility management (FR4 & 4.8)."""

    @abstractmethod
    def create_initiative_with_facilities(
        self,
        initiative: Initiative,
        facility_allocations: list[tuple[int, Decimal]],
        performed_by: str = "system",
    ) -> Initiative:
        pass

    @abstractmethod
    def assign_facility_to_initiative(
        self,
        initiative_id: int,
        facility_id: int,
        allocated_saving_co2e: Decimal,
        performed_by: str = "system",
    ) -> InitiativeFacility:
        pass

    @abstractmethod
    def get_initiative_by_id(self, initiative_id: int) -> Initiative:
        pass

    @abstractmethod
    def get_all_initiatives(self) -> list[Initiative]:
        pass

    @abstractmethod
    def get_facilities_for_initiative(self, initiative_id: int) -> list[dict]:
        pass

    @abstractmethod
    def estimate_initiative_saving(self, initiative_id: int) -> dict:
        pass
