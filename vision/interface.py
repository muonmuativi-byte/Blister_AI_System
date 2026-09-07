from abc import ABC, abstractmethod
from core.models import Inspection

class VisionInterface(ABC):
    @abstractmethod
    def inspect(self, product_id: str) -> Inspection:
        """Return OK/NG/ERROR/TIMEOUT for the supplied ID; never write the database."""
        raise NotImplementedError
