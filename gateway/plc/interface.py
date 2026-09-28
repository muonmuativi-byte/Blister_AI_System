"""Normalized contract shared by simulated and future physical PLC adapters."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TypedDict


class MachineSnapshot(TypedDict):
    """Current normalized telemetry fields supported by the gateway."""

    position_x: float
    speed: float
    counter: int
    alarm: int
    running: bool | None
    servo_ready: bool | None
    connected: bool


@dataclass(frozen=True, slots=True)
class ProductEvent:
    """Marker for one newly observed product trigger.

    Hardware correlation fields remain outside SW-H1A because no verified
    cycle/encoder contract exists yet.
    """


class PLCInterface(ABC):
    @abstractmethod
    def read_data(self) -> MachineSnapshot:
        """Return one normalized machine telemetry snapshot."""
        raise NotImplementedError

    @abstractmethod
    def read_product_event(self) -> ProductEvent | None:
        """Return and consume the event observed with the latest snapshot."""
        raise NotImplementedError
