"""Authenticated, read-only realtime delivery of the normalized dashboard snapshot."""
import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass

from fastapi import APIRouter, WebSocket
from fastapi.encoders import jsonable_encoder
from starlette.websockets import WebSocketDisconnect

from backend.auth import COOKIE_NAME
from core.settings import POLL_SECONDS, WEB_HOST, WEB_ORIGIN
from database.auth import InvalidSession, get_session
from database.service import snapshot


SESSION_RECHECK_SECONDS = 5.0
SEND_TIMEOUT_SECONDS = 2.0
MAX_CLIENTS = 32
SHUTDOWN_GRACE_SECONDS = 5.0
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SnapshotFailure:
    """Internal signal. Database details are never sent to the browser."""


@dataclass(frozen=True)
class SnapshotShutdown:
    """Internal shutdown signal; never sent as snapshot data."""


class CapacityError(RuntimeError):
    pass


class SnapshotHub:
    """One poller per process with one replace-latest queue per browser."""

    def __init__(self, reader=None, interval=POLL_SECONDS, max_clients=MAX_CLIENTS):
        self.reader = snapshot if reader is None else reader
        self.interval = interval
        self.max_clients = max_clients
        self.subscribers = set()
        self.task = None
        self.stopping = False
        self.demand = asyncio.Event()
        self.shutdown = asyncio.Event()

    async def start(self):
        if self.stopping:
            raise RuntimeError('A stopped hub cannot be restarted')
        if self.task is None:
            self.task = asyncio.create_task(self._run(), name='snapshot-publisher')

    async def stop(self, grace_seconds=SHUTDOWN_GRACE_SECONDS):
        # Stop admitting/scheduling work and notify sockets immediately. Never
        # cancel the publisher: cancelling to_thread does not stop its reader.
        self.stopping = True
        self.publish(SnapshotShutdown())
        self.subscribers.clear()
        self.demand.set()
        self.shutdown.set()
        task = self.task
        if task is None:
            return
        cancelled = False
        try:
            done, _ = await asyncio.wait((task,), timeout=grace_seconds)
            if not done:
                logger.warning('Snapshot shutdown is waiting for an in-flight synchronous read; cleanup is not complete')
        except asyncio.CancelledError:
            cancelled = True
        # Keep ownership even if shutdown itself is cancelled. Python cannot
        # kill this thread safely; a stuck DB call can delay process shutdown.
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                cancelled = True
        task.result()
        self.task = None
        if cancelled:
            raise asyncio.CancelledError

    async def subscribe(self):
        if self.stopping or self.task is None or self.task.done():
            raise CapacityError('Realtime publisher is unavailable')
        if len(self.subscribers) >= self.max_clients:
            raise CapacityError("Realtime client capacity reached")
        queue = asyncio.Queue(maxsize=1)
        self.subscribers.add(queue)
        self.demand.set()
        return queue

    async def unsubscribe(self, queue):
        self.subscribers.discard(queue)
        if not self.subscribers:
            self.demand.clear()

    def publish(self, value):
        for queue in tuple(self.subscribers):
            if queue.full():
                with suppress(asyncio.QueueEmpty):
                    queue.get_nowait()
            queue.put_nowait(value)

    async def _run(self):
        while not self.stopping:
            await self.demand.wait()
            if self.stopping:
                break
            if not self.subscribers:
                self.demand.clear()
                continue
            try:
                value = jsonable_encoder(await asyncio.to_thread(self.reader))
            except Exception:
                value = SnapshotFailure()
            if self.stopping:
                break
            self.publish(value)
            try:
                await asyncio.wait_for(self.shutdown.wait(), self.interval)
            except asyncio.TimeoutError:
                pass


@asynccontextmanager
async def realtime_lifespan(app):
    existing = getattr(app.state, 'snapshot_hub', None)
    if existing is not None and existing.task is not None:
        raise RuntimeError('Snapshot publisher lifespan is already active')
    hub = SnapshotHub()
    app.state.snapshot_hub = hub
    await hub.start()  # Idle: startup never opens a database connection.
    try:
        yield
    finally:
        await hub.stop()


router = APIRouter()


async def _session(token):
    try:
        return await asyncio.to_thread(get_session, token)
    except InvalidSession:
        return None


async def _close(websocket, code):
    with suppress(RuntimeError, WebSocketDisconnect, asyncio.TimeoutError):
        await asyncio.wait_for(websocket.close(code=code), SEND_TIMEOUT_SECONDS)


@router.websocket('/ws/snapshot')
async def websocket_snapshot(websocket: WebSocket):
    # A browser WebSocket has no custom CSRF header. Exact Origin, Host and the
    # existing HttpOnly session cookie form the same-origin security boundary.
    if websocket.headers.get('origin') != WEB_ORIGIN or websocket.url.hostname != WEB_HOST:
        await _close(websocket, 1008)
        return
    token = websocket.cookies.get(COOKIE_NAME)
    session = await _session(token)
    if session is None or session.role not in ('OBSERVER', 'MANAGER'):
        await _close(websocket, 1008)
        return
    hub = getattr(websocket.app.state, 'snapshot_hub', None)
    if hub is None:
        await _close(websocket, 1013)
        return
    try:
        queue = await hub.subscribe()
    except CapacityError:
        await _close(websocket, 1013)
        return

    receive_task = queue_task = None
    try:
        await websocket.accept()
        loop = asyncio.get_running_loop()
        checked_at = loop.time()
        receive_task = asyncio.create_task(websocket.receive())
        queue_task = asyncio.create_task(queue.get())
        while True:
            timeout = max(0.0, SESSION_RECHECK_SECONDS - (loop.time() - checked_at))
            done, _ = await asyncio.wait(
                (receive_task, queue_task), timeout=timeout,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if hub.stopping:
                await _close(websocket, 1001)
                return
            if receive_task in done:
                message = receive_task.result()
                if message['type'] == 'websocket.disconnect':
                    return
                # Snapshot transport is intentionally server-to-client only.
                await _close(websocket, 1008)
                return
            if queue_task in done:
                value = queue_task.result()
                if isinstance(value, SnapshotShutdown):
                    await _close(websocket, 1001)
                    return
                if isinstance(value, SnapshotFailure):
                    await _close(websocket, 1011)
                    return
                try:
                    await asyncio.wait_for(websocket.send_json(value), SEND_TIMEOUT_SECONDS)
                except asyncio.TimeoutError:
                    await _close(websocket, 1013)
                    return
                queue_task = asyncio.create_task(queue.get())
            if loop.time() - checked_at >= SESSION_RECHECK_SECONDS:
                current = await _session(token)
                if current is None or current.id != session.id or current.user_id != session.user_id:
                    await _close(websocket, 1008)
                    return
                session = current
                checked_at = loop.time()
    except (WebSocketDisconnect, RuntimeError):
        return
    finally:
        tasks = [task for task in (receive_task, queue_task) if task is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await hub.unsubscribe(queue)
