from core.models import Inspection
from vision.interface import VisionInterface

class SimulatedVision(VisionInterface):
    def __init__(self):
        self.count = 0

    def inspect(self, product_id):
        self.count += 1
        status = 'TIMEOUT' if self.count % 11 == 0 else 'ERROR' if self.count % 13 == 0 else 'NG' if self.count % 4 == 0 else 'OK'
        # Synthetic values and no image file: these are NOT measured performance/confidence.
        return Inspection(product_id=product_id, result=status,
                          defect_type='Missing tablet' if status == 'NG' else None,
                          confidence=None, inspection_time=0, sorted_to='UNKNOWN')
