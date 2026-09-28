"""Focused tests for the normalized PLC adapter boundary."""
import unittest
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from pydantic import ValidationError

from core.models import Machine
from gateway.main import build_frame
from gateway.plc.fake_plc import FakePLC
from gateway.plc.interface import AdapterHealth, MachineSnapshot, PLCInterface, ProductEvent


class InterfaceOnlyPLC(PLCInterface):
    """Test adapter deliberately exposing no FakePLC-specific attributes."""

    def __init__(self, events, *, snapshot=None, health=None):
        self._events = iter(events)
        self._pending = None
        self._snapshot = snapshot
        self._health = health or AdapterHealth('CONNECTED', datetime.now(timezone.utc))

    def read_data(self) -> MachineSnapshot:
        self._pending = ProductEvent() if next(self._events) else None
        return self._snapshot or {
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

    def get_health(self) -> AdapterHealth:
        return self._health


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
        self.assertEqual(plc.get_health().state, 'CONNECTED')
        self.assertIsNotNone(plc.get_health().last_success_at)
        self.assertIsNone(plc.get_health().last_error)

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
        self.assertIn('plc.get_health()', source)

    def test_simulation_sequence_remains_equivalent(self):
        plc = FakePLC()
        frames = [build_frame(uuid4(), seq, plc) for seq in range(8)]
        self.assertEqual([frame.machine.running for frame in frames], [False, False, True, True, True, True, True, True])
        self.assertEqual([frame.product_event for frame in frames], [False, False, True, False, True, False, True, False])
        self.assertEqual([frame.machine.counter for frame in frames], [0, 0, 1, 1, 2, 2, 3, 3])

    def test_disconnect_keeps_values_unavailable_and_preserves_last_success(self):
        plc = FakePLC()
        snapshots = [plc.read_data() for _ in range(18)]
        last_success = plc.get_health().last_success_at
        disconnected = plc.read_data()  # tick 18 of the existing deterministic lifecycle
        self.assertEqual(plc.get_health().state, 'DISCONNECTED')
        self.assertEqual(plc.get_health().last_success_at, last_success)
        self.assertTrue(snapshots[-1]['connected'])
        self.assertFalse(disconnected['connected'])
        for field in ('position_x','speed','counter','alarm','running','servo_ready'):
            self.assertIsNone(disconnected[field])
        self.assertIsNone(plc.read_product_event())

    def test_complete_24_tick_lifecycle_keeps_existing_cadence(self):
        plc = FakePLC()
        frames = [build_frame(uuid4(), seq, plc) for seq in range(24)]
        self.assertEqual([frame.machine.running for frame in frames],
                         [False,False] + [True]*16 + [None,None,False,False,True,True])
        self.assertEqual([frame.machine.connected for frame in frames],
                         [True]*18 + [False,False] + [True]*4)
        self.assertEqual([index for index,frame in enumerate(frames) if frame.product_event],
                         [2,4,6,8,10,12,14,16,22])
        self.assertEqual(frames[-1].machine.counter, 9)

    def test_connected_snapshot_can_represent_individually_unavailable_values(self):
        machine = Machine(position_x=None, speed=None, counter=None, alarm=None,
                          running=None, servo_ready=None, connected=True)
        self.assertIsNone(machine.speed)
        self.assertIsNone(machine.alarm)
        with self.assertRaisesRegex(ValidationError, 'must be unavailable'):
            Machine(position_x=0, speed=0, counter=0, alarm=0,
                    running=False, servo_ready=False, connected=False)

    def test_gateway_rejects_snapshot_health_conflict_without_fabricating_values(self):
        unavailable = dict(position_x=None,speed=None,counter=None,alarm=None,
                           running=None,servo_ready=None,connected=False)
        plc = InterfaceOnlyPLC([False], snapshot=unavailable,
                               health=AdapterHealth('DISCONNECTED'))
        frame = build_frame(uuid4(), 0, plc)
        self.assertFalse(frame.machine.connected)
        self.assertIsNone(frame.machine.speed)
        conflicting = InterfaceOnlyPLC([False], health=AdapterHealth('DISCONNECTED'))
        with self.assertRaisesRegex(ValueError, 'conflicts with adapter health'):
            build_frame(uuid4(), 0, conflicting)

    def test_adapter_health_requires_aware_last_success(self):
        aware = datetime.now(timezone.utc)
        health = AdapterHealth('ERROR', aware, 'read failed')
        self.assertEqual((health.state, health.last_success_at, health.last_error),
                         ('ERROR', aware, 'read failed'))
        with self.assertRaisesRegex(ValueError, 'include timezone'):
            AdapterHealth('CONNECTED', datetime.now())


if __name__ == '__main__':
    unittest.main()
