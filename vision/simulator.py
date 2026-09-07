from datetime import datetime, timezone
from core.models import Inspection
from vision.interface import VisionInterface

class SimulatedVision(VisionInterface):
    def __init__(self, results=None):
        self.count = 0
        self.results = tuple(results) if results is not None else None
        if self.results is not None and (not self.results or any(r not in ('OK','NG','ERROR','TIMEOUT') for r in self.results)):
            raise ValueError('Simulation results must be a nonempty normalized sequence')

    def inspect(self, product_id):
        self.count += 1
        status = 'TIMEOUT' if self.count % 11 == 0 else 'ERROR' if self.count % 13 == 0 else 'NG' if self.count % 4 == 0 else 'OK'
        if self.results is not None:
            status = self.results[(self.count - 1) % len(self.results)]
        # Synthetic values and no image file: these are NOT measured performance/confidence.
        return Inspection(product_id=product_id, timestamp=datetime.now(timezone.utc), source='SIMULATION', result=status,
                          defect_type='Missing tablet' if status == 'NG' else None,
                          confidence=None, inspection_time=0, sorted_to='UNKNOWN')


def simulate_sorting(inspection, sorted_to=None):
    """Explicit synthetic sorter acknowledgement; override permits mismatch scenarios."""
    if inspection.source != 'SIMULATION':
        raise ValueError('Simulated sorting requires SIMULATION source')
    target = sorted_to if sorted_to is not None else (inspection.result if inspection.result in ('OK','NG') else 'UNKNOWN')
    return Inspection.model_validate({**inspection.model_dump(), 'sorted_to': target})
