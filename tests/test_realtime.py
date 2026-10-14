import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from threading import Event, Lock
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import patch

from backend.main import app
from backend import realtime
from database.auth import InvalidSession, Session


def session(role='OBSERVER'):
    return Session('session-1', 'user-1', 'operator', role, datetime.now(timezone.utc))


class FakeWebSocket:
    def __init__(self, *, origin=None, host=None, cookie='token'):
        self.headers = {'origin': origin or realtime.WEB_ORIGIN}
        self.url = SimpleNamespace(hostname=host or realtime.WEB_HOST)
        self.cookies = {realtime.COOKIE_NAME: cookie} if cookie is not None else {}
        self.app = SimpleNamespace(state=SimpleNamespace())
        self.incoming = asyncio.Queue()
        self.accepted = False
        self.sent = []
        self.close_code = None

    async def accept(self, subprotocol=None):
        self.subprotocol = subprotocol
        self.accepted = True

    async def receive(self):
        return await self.incoming.get()

    async def send_json(self, value):
        self.sent.append(value)

    async def close(self, code=1000):
        self.close_code = code


class ManualHub:
    def __init__(self, error=None):
        self.queue = asyncio.Queue(maxsize=1)
        self.error = error
        self.subscribed = 0
        self.unsubscribed = 0
        self.stopping = False

    async def subscribe(self):
        if self.error:
            raise self.error
        self.subscribed += 1
        return self.queue

    async def unsubscribe(self, queue):
        self.unsubscribed += 1


async def wait_until(predicate, timeout=0.3):
    async def poll():
        while not predicate():
            await asyncio.sleep(0.001)
    await asyncio.wait_for(poll(), timeout)


class RealtimeRouteTests(IsolatedAsyncioTestCase):
    async def run_socket(self, websocket, hub, session_result=None):
        result = session_result if session_result is not None else session()
        websocket.app.state.snapshot_hub = hub
        self.enterContext(patch.object(realtime, 'get_session', return_value=result))
        task = asyncio.create_task(realtime.websocket_snapshot(websocket))
        await wait_until(lambda: websocket.accepted or websocket.close_code is not None)
        return task

    async def test_observer_and_manager_are_accepted_by_cookie_session(self):
        for role in ('OBSERVER', 'MANAGER'):
            websocket, hub = FakeWebSocket(), ManualHub()
            task = await self.run_socket(websocket, hub, session(role))
            self.assertTrue(websocket.accepted)
            await websocket.incoming.put({'type': 'websocket.disconnect'})
            await task
            self.assertEqual(hub.unsubscribed, 1)

    async def test_anonymous_and_query_token_are_rejected(self):
        websocket = FakeWebSocket(cookie=None)
        with patch.object(realtime, 'get_session', side_effect=InvalidSession):
            await realtime.websocket_snapshot(websocket)
        self.assertFalse(websocket.accepted)
        self.assertEqual(websocket.close_code, 1008)

    async def test_origin_and_host_must_match_configured_web_origin(self):
        for websocket in (
            FakeWebSocket(origin='https://evil.invalid'),
            FakeWebSocket(host='evil.invalid'),
        ):
            with patch.object(realtime, 'get_session') as lookup:
                await realtime.websocket_snapshot(websocket)
            lookup.assert_not_called()
            self.assertEqual(websocket.close_code, 1008)

    async def test_snapshot_preserves_normalized_fields_and_nulls(self):
        websocket, hub = FakeWebSocket(), ManualHub()
        task = await self.run_socket(websocket, hub)
        payload = {
            'run': {'id': 'run-1', 'source': 'SIMULATION'},
            'as_of': '2026-10-09T01:02:03+00:00',
            'current_machine': {'status': 'DISCONNECTED', 'running': None, 'servo_ready': None,
                                'sample': {'speed': None, 'alarm': None}},
            'active_alarms': [], 'products': [],
            'vision_status': {'OK': 0, 'NG': 0, 'ERROR': 0, 'TIMEOUT': 0},
        }
        await hub.queue.put(payload)
        await wait_until(lambda: bool(websocket.sent))
        self.assertEqual(websocket.sent, [payload])
        await websocket.incoming.put({'type': 'websocket.disconnect'})
        await task

    async def test_client_messages_are_rejected_as_read_only(self):
        websocket, hub = FakeWebSocket(), ManualHub()
        task = await self.run_socket(websocket, hub)
        await websocket.incoming.put({'type': 'websocket.receive', 'text': 'START'})
        await task
        self.assertEqual(websocket.close_code, 1008)

    async def test_revoked_session_is_closed_on_bounded_recheck(self):
        websocket, hub = FakeWebSocket(), ManualHub()
        websocket.app.state.snapshot_hub = hub
        with patch.object(realtime, 'SESSION_RECHECK_SECONDS', 0.01), patch.object(realtime, 'get_session', side_effect=[session(), InvalidSession()]):
            await realtime.websocket_snapshot(websocket)
        self.assertTrue(websocket.accepted)
        self.assertEqual(websocket.close_code, 1008)
        self.assertEqual(hub.unsubscribed, 1)

    async def test_capacity_and_snapshot_failure_close_without_data_leak(self):
        websocket = FakeWebSocket()
        task = await self.run_socket(websocket, ManualHub(realtime.CapacityError()))
        await task
        self.assertEqual(websocket.close_code, 1013)
        websocket, hub = FakeWebSocket(), ManualHub()
        task = await self.run_socket(websocket, hub)
        await hub.queue.put(realtime.SnapshotFailure())
        await task
        self.assertEqual(websocket.close_code, 1011)
        self.assertEqual(websocket.sent, [])


class SnapshotHubTests(IsolatedAsyncioTestCase):
    async def test_clients_share_one_reader_and_unsubscribe_cleanly(self):
        calls = 0
        def reader():
            nonlocal calls
            calls += 1
            return {'as_of': datetime(2026, 10, 9, tzinfo=timezone.utc), 'value': calls}
        hub = realtime.SnapshotHub(reader=reader, interval=60, max_clients=2)
        await hub.start()
        self.addAsyncCleanup(hub.stop)
        first = await hub.subscribe()
        second = await hub.subscribe()
        one, two = await asyncio.gather(first.get(), second.get())
        self.assertEqual(calls, 1)
        self.assertEqual(one, two)
        self.assertEqual(one['as_of'], '2026-10-09T00:00:00+00:00')
        await hub.unsubscribe(first)
        self.assertIsNotNone(hub.task)
        publisher = hub.task
        await hub.unsubscribe(second)
        self.assertIs(hub.task, publisher)
        self.assertFalse(publisher.done())
        await hub.stop()
        self.assertIsNone(hub.task)

    async def test_slow_client_queue_is_replace_latest_and_bounded(self):
        hub = realtime.SnapshotHub(reader=lambda: {}, interval=60)
        queue = asyncio.Queue(maxsize=1)
        hub.subscribers.add(queue)
        hub.publish({'seq': 1})
        hub.publish({'seq': 2})
        self.assertEqual(queue.qsize(), 1)
        self.assertEqual(queue.get_nowait(), {'seq': 2})

    async def test_capacity_is_bounded(self):
        hub = realtime.SnapshotHub(reader=lambda: {}, interval=60, max_clients=1)
        await hub.start()
        self.addAsyncCleanup(hub.stop)
        queue = await hub.subscribe()
        with self.assertRaises(realtime.CapacityError):
            await hub.subscribe()
        await hub.unsubscribe(queue)


class RealtimeRegistrationTests(TestCase):
    def test_installed_uvicorn_supports_websocket_upgrade(self):
        # A registered ASGI route is insufficient when Uvicorn lacks a WS driver.
        # Config.load is offline: it neither binds a socket nor starts lifespan/DB.
        from uvicorn import Config
        from uvicorn.protocols.websockets.websockets_sansio_impl import WebSocketsSansIOProtocol

        for mode in ('auto', 'websockets-sansio'):
            with self.subTest(mode=mode):
                config = Config(app, ws=mode, log_config=None)
                config.load()
                self.assertIs(config.ws_protocol_class, WebSocketsSansIOProtocol)

    def test_snapshot_websocket_route_is_registered(self):
        self.assertEqual(str(app.url_path_for('websocket_snapshot')), '/ws/snapshot')



class BlockingReader:
    """Finite safety timeout even if an assertion fails; no database/network."""
    def __init__(self):
        self.entered = Event()
        self.release = Event()
        self.lock = Lock()
        self.calls = self.active = self.peak = 0

    def __call__(self):
        with self.lock:
            self.calls += 1
            self.active += 1
            self.peak = max(self.peak, self.active)
        self.entered.set()
        try:
            if not self.release.wait(3):
                raise TimeoutError('Test reader was not released')
            return {'as_of': '2026-10-09T00:00:00Z'}
        finally:
            with self.lock:
                self.active -= 1


class LifecycleRegressionTests(IsolatedAsyncioTestCase):
    async def start_hub(self, reader, **kwargs):
        hub = realtime.SnapshotHub(reader=reader, **kwargs)
        await hub.start()
        return hub

    async def cleanup_hub(self, hub, reader):
        reader.release.set()
        await asyncio.wait_for(hub.stop(), 2)
        await wait_until(lambda: reader.active == 0, timeout=2)

    async def test_disconnect_then_reconnect_during_blocked_read_never_overlaps(self):
        reader = BlockingReader()
        hub = await self.start_hub(reader, interval=60)
        try:
            first = await hub.subscribe()
            await wait_until(reader.entered.is_set)
            publisher = hub.task
            await hub.unsubscribe(first)
            second = await hub.subscribe()
            # A threadpool barrier ensures a replacement reader, if scheduled,
            # has had an opportunity to enter before the original is released.
            await asyncio.to_thread(lambda: None)
            self.assertEqual(reader.peak, 1)
            self.assertIs(hub.task, publisher)
            reader.release.set()
            await asyncio.wait_for(second.get(), 1)
            self.assertEqual(reader.calls, 1)
        finally:
            await self.cleanup_hub(hub, reader)

    async def test_rapid_churn_keeps_one_publisher_and_one_reader(self):
        reader = BlockingReader()
        hub = await self.start_hub(reader, interval=60)
        try:
            queue = await hub.subscribe()
            await wait_until(reader.entered.is_set)
            publisher = hub.task
            for _ in range(20):
                await hub.unsubscribe(queue)
                queue = await hub.subscribe()
                await asyncio.to_thread(lambda: None)
            self.assertEqual(reader.peak, 1)
            self.assertEqual(reader.calls, 1)
            self.assertIs(hub.task, publisher)
            self.assertEqual(len(hub.subscribers), 1)
            self.assertEqual(sum(t is publisher for t in asyncio.all_tasks()), 1)
        finally:
            await self.cleanup_hub(hub, reader)

    async def test_app_lifespan_owns_idle_hub_without_reading_database(self):
        with patch.object(realtime, 'snapshot', side_effect=AssertionError('No startup DB access')) as read:
            async with app.router.lifespan_context(app):
                hub = app.state.snapshot_hub
                publisher = hub.task
                await hub.start()
                self.assertIs(hub.task, publisher)
                await asyncio.sleep(0)
                read.assert_not_called()
                self.assertFalse(publisher.done())
            self.assertTrue(publisher.done())
            self.assertTrue(hub.stopping)
            self.assertEqual(len(hub.subscribers), 0)

    async def test_shutdown_notifies_clients_and_drains_blocked_reader_without_replacement(self):
        reader = BlockingReader()
        hub = await self.start_hub(reader, interval=0.001)
        shutdown = None
        try:
            queue = await hub.subscribe()
            await wait_until(reader.entered.is_set)
            with self.assertLogs('backend.realtime', level='WARNING'):
                shutdown = asyncio.create_task(hub.stop(grace_seconds=0.01))
                signal = await asyncio.wait_for(queue.get(), 1)
                self.assertIsInstance(signal, realtime.SnapshotShutdown)
                await asyncio.sleep(0.03)
                self.assertFalse(shutdown.done())
                self.assertFalse(hub.task.done())
                self.assertEqual(reader.active, 1)
                with self.assertRaises(realtime.CapacityError):
                    await hub.subscribe()
                reader.release.set()
                await asyncio.wait_for(shutdown, 1)
            self.assertEqual(reader.calls, 1)
            self.assertEqual(reader.active, 0)
            self.assertEqual(len(hub.subscribers), 0)
            self.assertIsNone(hub.task)
        finally:
            reader.release.set()
            if shutdown is not None:
                await asyncio.wait_for(shutdown, 2)
            await self.cleanup_hub(hub, reader)


    async def test_idle_after_last_disconnect_and_resume_reuse_publisher(self):
        calls = 0
        def reader():
            nonlocal calls
            calls += 1
            return {'count': calls}
        hub = await self.start_hub(reader, interval=0.01)
        self.addAsyncCleanup(hub.stop)
        first = await hub.subscribe()
        await asyncio.wait_for(first.get(), 1)
        publisher = hub.task
        await hub.unsubscribe(first)
        await asyncio.sleep(0.03)
        self.assertEqual(calls, 1)
        second = await hub.subscribe()
        self.assertEqual((await asyncio.wait_for(second.get(), 1))['count'], 2)
        self.assertIs(hub.task, publisher)

    async def test_lifespan_shutdown_closes_socket_before_blocked_reader_finishes(self):
        reader = BlockingReader()
        hub = realtime.SnapshotHub(reader=reader, interval=60)
        websocket = FakeWebSocket()
        websocket.app = app
        connection = shutdown = None
        with patch.object(realtime, 'SnapshotHub', return_value=hub), patch.object(realtime, 'get_session', return_value=session()):
            lifecycle = app.router.lifespan_context(app)
            await lifecycle.__aenter__()
            try:
                connection = asyncio.create_task(realtime.websocket_snapshot(websocket))
                await wait_until(reader.entered.is_set)
                shutdown = asyncio.create_task(lifecycle.__aexit__(None, None, None))
                await asyncio.wait_for(connection, 1)
                self.assertEqual(websocket.close_code, 1001)
                self.assertEqual(hub.subscribers, set())
                self.assertFalse(shutdown.done())
                self.assertEqual(reader.active, 1)
                reader.release.set()
                await asyncio.wait_for(shutdown, 1)
                self.assertEqual(reader.active, 0)
                self.assertIsNone(hub.task)
            finally:
                reader.release.set()
                if connection is not None and not connection.done():
                    await websocket.incoming.put({'type': 'websocket.disconnect'})
                    await asyncio.wait_for(connection, 1)
                if shutdown is None:
                    await lifecycle.__aexit__(None, None, None)
                else:
                    await asyncio.wait_for(shutdown, 1)

    async def test_cancelled_shutdown_retains_ownership_until_reader_returns(self):
        reader = BlockingReader()
        hub = await self.start_hub(reader, interval=60)
        shutdown = None
        try:
            await hub.subscribe()
            await wait_until(reader.entered.is_set)
            shutdown = asyncio.create_task(hub.stop())
            await wait_until(lambda: hub.stopping)
            shutdown.cancel()
            await asyncio.sleep(0)
            self.assertFalse(shutdown.done())
            self.assertFalse(hub.task.done())
            self.assertEqual(reader.active, 1)
            reader.release.set()
            with self.assertRaises(asyncio.CancelledError):
                await asyncio.wait_for(shutdown, 1)
            self.assertEqual(reader.active, 0)
            self.assertIsNone(hub.task)
        finally:
            reader.release.set()
            if shutdown is not None:
                await asyncio.gather(shutdown, return_exceptions=True)
            await self.cleanup_hub(hub, reader)

    async def test_slow_socket_send_times_out_and_releases_subscription(self):
        websocket, hub = FakeWebSocket(), ManualHub()
        websocket.app.state.snapshot_hub = hub
        send_started, send_cancelled = asyncio.Event(), asyncio.Event()
        async def blocked_send(value):
            send_started.set()
            try:
                await asyncio.Event().wait()
            finally:
                send_cancelled.set()
        websocket.send_json = blocked_send
        with patch.object(realtime, 'get_session', return_value=session()), patch.object(realtime, 'SEND_TIMEOUT_SECONDS', 0.01):
            connection = asyncio.create_task(realtime.websocket_snapshot(websocket))
            await wait_until(lambda: websocket.accepted)
            await hub.queue.put({'as_of': '2026-10-09T00:00:00Z'})
            await asyncio.wait_for(send_started.wait(), 1)
            await asyncio.wait_for(connection, 1)
        self.assertTrue(send_cancelled.is_set())
        self.assertEqual(websocket.close_code, 1013)
        self.assertEqual(hub.unsubscribed, 1)
