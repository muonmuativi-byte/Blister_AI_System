"""Repeatable machine scenarios; product events are explicit, not every poll."""
from gateway.plc.interface import PLCInterface

class FakePLC(PLCInterface):
    def __init__(self):
        self.tick = 0
        self.counter = 0
        self.product_event = False

    def read_data(self):
        phase = self.tick % 24
        running = phase not in (0,1,20,21)
        connected = phase not in (18,19)
        self.product_event = connected and running and self.tick % 2 == 0
        if self.product_event:
            self.counter += 1
        speed = 0 if not running else 1500 if phase in (8,9,10) else 200 if phase in (14,15) else 1000
        data = {'position_x': float(self.tick % 100), 'speed': speed, 'counter': self.counter,
                'alarm': int(phase in (10,11,12,18)), 'running': running if connected else None,
                'servo_ready': phase not in (10,11,12) if connected else None, 'connected': connected}
        self.tick += 1
        return data
