from abc import ABC, abstractmethod

from entity.ReductionTarget import ReductionTarget


class IReductionTargetService(ABC):
    """Service contract for ReductionTarget management (FR4 & BR3)."""

    @abstractmethod
    def add_reduction_target(
        self, target: ReductionTarget, performed_by: str = "system"
    ) -> ReductionTarget:
        pass

    @abstractmethod
    def get_reduction_target_by_id(self, target_id: int) -> ReductionTarget:
        pass

    @abstractmethod
    def get_all_reduction_targets(self) -> list[ReductionTarget]:
        pass

    @abstractmethod
    def update_reduction_target(
        self, target: ReductionTarget, performed_by: str = "system"
    ) -> ReductionTarget:
        pass
