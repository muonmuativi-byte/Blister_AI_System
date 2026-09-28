"""Focused tests for the normalized PLC adapter boundary."""
import unittest
from pathlib import Path
from uuid import uuid4

from gateway.main import build_frame
from gateway.plc.fake_plc import FakePLC
from gateway.plc.interface import MachineSnapshot, PLCInterface, ProductEvent


class InterfaceOnlyPLC(PLCInterface):
    """Test adapter deliberately exposing no FakePLC-specific attributes."""

    def __init__(self, events):
        self._events = iter(events)
        self._pending = None

    def read_data(self) -> MachineSnapshot:
        self._pending = ProductEvent() if next(self._events) else None
        return {
            'position_x': 1.0,
            'speed': 1000.0,
            'counter': 1,
            'alarm': 0,
            'running': True,
            'servo_ready': True,
            'connected': True,
        }

    def read_product_event(self) -> ProductEvent | None:
        event = self._pending
        self._pending = None
        return event


class PLCContractTests(unittest.TestCase):
    def test_fake_plc_satisfies_interface_and_snapshot_shape(self):
        plc: PLCInterface = FakePLC()
        self.assertIsInstance(plc, PLCInterface)
        snapshot = plc.read_data()
        self.assertEqual(
            set(snapshot),
            {'position_x', 'speed', 'counter', 'alarm', 'running', 'servo_ready', 'connected'},
        )
        self.assertEqual(snapshot['connected'], True)
        self.assertIsNone(plc.read_product_event())
        self.assertFalse(hasattr(plc, 'product_event'))

    def test_product_event_is_explicit_and_consumed_once(self):
        plc: PLCInterface = FakePLC()
        plc.read_data()  # tick 0: stopped
        self.assertIsNone(plc.read_product_event())
        plc.read_data()  # tick 1: stopped
        self.assertIsNone(plc.read_product_event())
        snapshot = plc.read_data()  # tick 2: running simulated trigger
        event = plc.read_product_event()
        self.assertIsInstance(event, ProductEvent)
        self.assertEqual(snapshot['counter'], 1)
        self.assertIsNone(plc.read_product_event())

    def test_gateway_uses_only_interface_for_event(self):
        plc = InterfaceOnlyPLC([True, False])
        self.assertFalse(hasattr(plc, 'product_event'))
        triggered = build_frame(uuid4(), 0, plc)
        idle = build_frame(uuid4(), 1, plc)
        self.assertTrue(triggered.product_event)
        self.assertFalse(idle.product_event)

    def test_gateway_has_no_direct_fake_plc_event_access(self):
        source = Path('gateway/main.py').read_text(encoding='utf-8')
        self.assertNotIn('plc.product_event', source)
        self.assertIn('plc.read_product_event()', source)

    def test_simulation_sequence_remains_equivalent(self):
        plc = FakePLC()
        frames = [build_frame(uuid4(), seq, plc) for seq in range(8)]
        self.assertEqual([frame.machine.running for frame in frames], [False, False, True, True, True, True, True, True])
        self.assertEqual([frame.product_event for frame in frames], [False, False, True, False, True, False, True, False])
        self.assertEqual([frame.machine.counter for frame in frames], [0, 0, 1, 1, 2, 2, 3, 3])


if __name__ == '__main__':
    unittest.main()
