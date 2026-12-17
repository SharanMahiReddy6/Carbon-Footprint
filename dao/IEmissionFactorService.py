from abc import ABC, abstractmethod

from entity.EmissionFactor import EmissionFactor


class IEmissionFactorService(ABC):
    """Service contract for annual EmissionFactor management (FR2)."""

    @abstractmethod
    def add_emission_factor(
        self, factor: EmissionFactor, performed_by: str = "system"
    ) -> EmissionFactor:
        pass

    @abstractmethod
    def get_emission_factor_by_id(self, factor_id: int) -> EmissionFactor:
        pass

    @abstractmethod
    def get_emission_factor_by_type_and_year(
        self, activity_type_id: int, year: int
    ) -> EmissionFactor:
        pass

    @abstractmethod
    def get_all_emission_factors(self) -> list[EmissionFactor]:
        pass

    @abstractmethod
    def update_emission_factor(
        self, factor: EmissionFactor, performed_by: str = "system"
    ) -> EmissionFactor:
        pass
