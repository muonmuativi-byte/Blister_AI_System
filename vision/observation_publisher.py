"""Standard-library publisher for an external worker. Import/submit do no I/O.

Call start() explicitly; close() before worker exit. There is one pending value,
no replay of failed requests and no camera/YOLO dependency in this module.
"""
import ipaddress
import json
import re
import threading
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from uuid import uuid4


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ObservationPublisher:
    def __init__(self, url, token, source, *, send=None, clock=time.monotonic):
        parsed = urlsplit(url)
        try:
            local = ipaddress.ip_address(parsed.hostname).is_loopback
        except (ValueError, TypeError):
            local = False
        if (parsed.scheme != 'http' or not local or parsed.username or parsed.password
                or parsed.query or parsed.fragment or parsed.path != '/internal/vision/observations'):
            raise ValueError('Publisher requires a direct loopback HTTP ingest URL')
        if not re.fullmatch(r'[A-Za-z0-9_-]{43,128}', token) or source not in ('REAL', 'SIMULATION'):
            raise ValueError('Invalid publisher service configuration')
        self.url, self._token, self.source = url, token, source
        self.session_id = str(uuid4())
        self.sequence = 0
        self._send = send or self._http_send
        self.clock = clock
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._pending = None
        self._thread = None
        self.next_send = float('-inf')
        self.backoff = 0.2
        self.last_status = 'NOT_STARTED'

    def submit(self, observation):
        # Snapshot caller data now; never mutate or queue references to camera buffers.
        value = dict(observation)
        if value.get('source', self.source) != self.source or value.get('product_id') is not None:
            raise ValueError('Observation source/identity conflicts with publisher')
        with self._lock:
            if self._stop.is_set():
                raise RuntimeError('Publisher is closed')
            value.update(source=self.source, producer_session_id=self.session_id,
                         sequence=self.sequence, server_received_at=None, product_id=None)
            raw = json.dumps(value, allow_nan=False, separators=(',', ':')).encode('utf-8')
            if len(raw) > 65536:
                raise ValueError('Observation too large')
            self.sequence += 1
            self._pending = raw
        self._wake.set()

    def _http_send(self, raw):
        opener = build_opener(ProxyHandler({}), NoRedirect())
        request = Request(self.url, data=raw, headers={
            'Content-Type': 'application/json', 'Authorization': 'Bearer ' + self._token}, method='POST')
        with opener.open(request, timeout=1.0) as response:
            return response.status == 202

    def send_pending(self):
        """One send attempt; intended for the owned thread or an offline test driver."""
        if self._stop.is_set() or self.clock() < self.next_send:
            return False
        with self._lock:
            raw, self._pending = self._pending, None
        if raw is None:
            return False
        try:
            success = self._send(raw)
        except Exception:
            success = False  # Never log credential/URL/SDK exception text.
        self.last_status = 'ACCEPTED' if success else 'UNAVAILABLE'
        self.backoff = 0.2 if success else min(5.0, max(0.5, self.backoff * 2))
        self.next_send = self.clock() + self.backoff
        return success

    def start(self):
        if self._thread is not None or self._stop.is_set():
            raise RuntimeError('Publisher already started or closed')
        self._thread = threading.Thread(target=self._run, name='vision-observation-publisher', daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            self._wake.wait(0.2)
            self._wake.clear()
            self.send_pending()
            self._stop.wait(max(0.01, min(0.2, self.next_send-self.clock())))

    def close(self):
        self._stop.set()
        self._wake.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            if self._thread.is_alive():
                raise RuntimeError('Publisher request has not finished closing')
        with self._lock:
            self._pending = None
