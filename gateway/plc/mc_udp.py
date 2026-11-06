"""Explicit, single-request Mitsubishi MC UDP reads; no runtime or network on import.

Only connected-CPU Binary 3E D-word reads (0401/0000) are supported.
Evidence fields are operator records, not independently verified permissions.
"""
from dataclasses import dataclass
from ipaddress import IPv4Address
import math
import re
import socket
import struct


# Connected CPU only: network 00, PC FF, module I/O 03FF, station 00.
_ROUTE = bytes.fromhex('00 ff ff 03 00')
_READ = bytes.fromhex('01 04 00 00')  # 0401, subcommand 0000; never caller supplied.
_TYPES = {'uint16': (1, False), 'int16': (1, True),
          'uint32': (2, False), 'int32': (2, True)}


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


@dataclass(frozen=True)
class MCReadConfig:
    """One exact target and integer width; there is no default device or address map.

    A 32-bit read covers device and device+1: approval must cover both words.
    Scale/offset may describe raw identity decoding; they do not prove semantics.
    """
    ip: str
    port: int
    device: str
    datatype: str
    timeout_seconds: float = 3.0
    scale: float | None = None
    offset: float | None = None
    unit: str | None = None
    expected_raw: int | None = None
    # Human evidence, not automatically established by socket/UDP success.
    readback_evidence: str = ''
    gx_monitor_evidence: str = ''
    active_open_setting_evidence: str = ''
    user_approval: str = ''

    def __post_init__(self):
        if not isinstance(self.ip, str):
            raise ValueError('ip must be a literal IPv4 address')
        ip = IPv4Address(self.ip)  # No DNS lookup.
        if ip.is_multicast or ip.is_unspecified or ip.is_reserved or int(ip) == 0xffffffff:
            raise ValueError('ip must be a unicast IPv4 address')
        if type(self.port) is not int or not (1025 <= self.port <= 65534) or 5000 <= self.port <= 5009:
            raise ValueError('port must be 1025..4999 or 5010..65534')
        if not isinstance(self.datatype, str) or self.datatype not in _TYPES:
            raise ValueError('datatype must be uint16/int16/uint32/int32')
        if not isinstance(self.device, str) or not re.fullmatch(r'D(0|[1-9][0-9]{0,7})', self.device):
            raise ValueError('device must be D followed by a canonical decimal address')
        if self.address + self.word_count - 1 > 0xffffff:
            raise ValueError('device range exceeds the 24-bit MC field; CPU range still requires evidence')
        if not _finite(self.timeout_seconds) or not 0.1 <= self.timeout_seconds <= 10:
            raise ValueError('timeout_seconds must be finite, 0.1..10')
        for name in ('scale', 'offset'):
            value = getattr(self, name)
            if value is not None and not _finite(value):
                raise ValueError(f'{name} must be finite or null')
        if self.scale == 0:
            raise ValueError('scale must not be zero')
        if self.unit is not None and (not isinstance(self.unit, str) or not self.unit.strip()):
            raise ValueError('unit must be nonempty text or null')
        if self.expected_raw is not None:
            bits = self.word_count * 16
            low, high = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if self.signed else (0, (1 << bits) - 1)
            if type(self.expected_raw) is not int or not low <= self.expected_raw <= high:
                raise ValueError('expected_raw is outside the selected integer datatype')
        for name in ('readback_evidence', 'gx_monitor_evidence', 'active_open_setting_evidence', 'user_approval'):
            if not isinstance(getattr(self, name), str):
                raise ValueError(f'{name} must be text')

    @property
    def address(self):
        return int(self.device[1:])

    @property
    def word_count(self):
        return _TYPES[self.datatype][0]

    @property
    def signed(self):
        return _TYPES[self.datatype][1]

    def require_live_evidence(self):
        for name in ('scale', 'offset', 'unit', 'expected_raw', 'readback_evidence',
                     'gx_monitor_evidence', 'active_open_setting_evidence', 'user_approval'):
            value = getattr(self, name)
            if value is None or (isinstance(value, str) and not value.strip()):
                raise ValueError(f'Live request blocked: missing {name}')


@dataclass(frozen=True)
class MCBlockReadConfig(MCReadConfig):
    """Raw D words only; no invented scaling or expected monitor value."""
    count: int = 1

    def __post_init__(self):
        if type(self.count) is not int or not 1 <= self.count <= 64:
            raise ValueError('Block count must be 1..64')
        super().__post_init__()
        if self.datatype != 'uint16' or any(v is not None for v in
                (self.scale, self.offset, self.unit, self.expected_raw)):
            raise ValueError('Block reads return raw words only')

    @property
    def word_count(self):
        return self.count

    def require_live_evidence(self):
        for name in ('readback_evidence', 'active_open_setting_evidence', 'user_approval'):
            if not getattr(self, name).strip():
                raise ValueError(f'Live block read blocked: missing {name}')


class MCReadError(RuntimeError):
    """Failure retaining received bytes; missing response is never a zero value."""

    def __init__(self, message, raw=None, end_code=None, *, kind='PROTOCOL_ERROR',
                 request=None, sender=None):
        super().__init__(message)
        self.raw = raw
        self.end_code = end_code
        self.kind = kind
        self.request = request
        self.sender = sender


class MCMailboxUDPExchange:
    """One datagram exchange for the fixed Mailbox V2 read/write allowlist.

    The caller owns transaction gates and correlation.  This transport accepts
    only official frames for D1000..D1063 writes and D1100..D1115 reads; it
    cannot address M/Y devices or the Direct Demo area.
    """
    def __init__(self, ip, port, *, timeout_seconds=1.0):
        parsed = IPv4Address(ip)
        if parsed.is_multicast or parsed.is_unspecified or parsed.is_reserved:
            raise ValueError('Mailbox target must be a unicast IPv4 address')
        if type(port) is not int or not 1025 <= port <= 65534:
            raise ValueError('Mailbox UDP port outside allowed range')
        if (type(timeout_seconds) not in (int, float) or isinstance(timeout_seconds, bool)
                or not math.isfinite(timeout_seconds) or not .1 <= timeout_seconds <= 10):
            raise ValueError('Mailbox timeout must be finite, 0.1..10 seconds')
        self.ip, self.port, self.timeout_seconds = str(parsed), port, float(timeout_seconds)

    @staticmethod
    def _validate_request(frame):
        if (not isinstance(frame, bytes) or len(frame) < 21 or frame[:2] != b'\x50\x00'
                or frame[2:7] != _ROUTE or int.from_bytes(frame[7:9], 'little') != len(frame)-9
                or frame[9:11] != b'\x10\x00' or frame[14:15] != b'\x00'
                or frame[18:19] != b'\xa8'):
            raise ValueError('Only canonical connected-CPU D-word Mailbox frames are allowed')
        command = frame[11:15]
        address = int.from_bytes(frame[15:18], 'little')
        count = int.from_bytes(frame[19:21], 'little')
        if command == _READ:
            # Read-only RevD cold-start evidence; no M/Y, positioning, or arbitrary D access.
            approved_reads = {
                (1100, 16), (200, 1), (270, 1), (1063, 1),
                (1400, 2), (1470, 1), (1474, 2), (1480, 4),
                (3180, 1), (3182, 1), (3184, 1),
                # Executor v3 / durable-reconciliation observation only.
                (3180, 7), (3000, 64), (3100, 64),
                (3700, 20), (3716, 1), (3720, 64),
                (4000, 64), (4064, 6), (4070, 1),
            }
            if (address, count) not in approved_reads or len(frame) != 21:
                raise ValueError('Live Mailbox read is outside exact RevD allowlist')
        elif command == bytes.fromhex('01 14 00 00'):
            if not (1000 <= address and 1 <= count <= 63
                    and address + count - 1 <= 1063 and len(frame) == 21 + count*2):
                raise ValueError('Live Mailbox write outside D1000..D1063 allowlist')
            if not ((address, count) in ((1063, 1), (1000, 63))):
                raise ValueError('Live write must be commit word or exact 63-word staging block')
        else:
            raise ValueError('Only MC 0401/1401 subcommand 0000 is allowed')

    def __call__(self, frame):
        self._validate_request(frame)
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(self.timeout_seconds)
                sock.sendto(frame, (self.ip, self.port))
                raw, sender = sock.recvfrom(4096)
        except socket.timeout as exc:
            raise MCReadError('Mailbox UDP timeout', request=frame,
                              kind='TIMEOUT') from exc
        except OSError as exc:
            raise MCReadError(f'Mailbox UDP socket error: {exc}', request=frame,
                              kind='SOCKET_ERROR') from exc
        if sender != (self.ip, self.port):
            raise MCReadError('Mailbox response sender mismatch', raw,
                              request=frame, sender=sender)
        return raw


def build_read_request(config: MCReadConfig) -> bytes:
    # SH-080008-AB Appendix 7, binary 3E example; D code per SH-080811ENG-Y 5.1.2.
    # Timer 0010 is ignored by the built-in CPU (5.1.3); socket timeout is mandatory.
    body = (bytes.fromhex('10 00') + _READ + config.address.to_bytes(3, 'little')
            + b'\xa8' + struct.pack('<H', config.word_count))
    return b'\x50\x00' + _ROUTE + struct.pack('<H', len(body)) + body


def build_mailbox_frame(address, count, *, allowlist, words=None):
    """Pure 3E D-word codec for OFFLINE mailbox tests. No network/live permission.

    words=None means0401; explicit words means1401/0000. Caller supplies an exact
    mailbox range, never a Y/M/output target. Existing scalar reader is unchanged.
    """
    if (type(address) is not int or type(count) is not int or not 1 <= count <= 64
            or not 0 <= address <= 0xffffff-count+1
            or not any(lo <= address and address+count-1 <= hi for lo, hi in allowlist)):
        raise ValueError('Mailbox address/count outside allowlist')
    if words is not None and (len(words) != count or any(type(w) is not int or not 0 <= w <= 65535 for w in words)):
        raise ValueError('Require unsigned16 words, low word first for multiword fields')
    command = _READ if words is None else bytes.fromhex('01 14 00 00')
    body = (b'\x10\x00' + command + address.to_bytes(3,'little') + b'\xa8'
            + struct.pack('<H',count))
    if words is not None:
        body += struct.pack('<'+'H'*count,*words)
    return b'\x50\x00' + _ROUTE + struct.pack('<H',len(body)) + body


def parse_mailbox_response(raw, *, write=False, count=0):
    """Strict mailbox read/write response codec; protocol endcode is not Ladder ACK."""
    if (len(raw)<11 or raw[:2]!=b'\xd0\x00' or raw[2:7]!=_ROUTE
            or int.from_bytes(raw[7:9],'little')!=len(raw)-9):
        raise MCReadError('Malformed mailbox response',raw)
    code=int.from_bytes(raw[9:11],'little')
    if code:
        raise MCReadError(f'MC mailbox end code 0x{code:04X}',raw,code)
    expected=0 if write else count*2
    if len(raw[11:])!=expected:
        raise MCReadError('Mailbox response payload length mismatch',raw,code)
    return [] if write else list(struct.unpack('<'+'H'*count,raw[11:]))


def parse_read_response(raw: bytes, config: MCReadConfig) -> dict:
    if len(raw) < 11:
        raise MCReadError('Truncated response: minimum 11 bytes required', raw)
    if raw[:2] != b'\xd0\x00':
        raise MCReadError('Invalid 3E binary response subheader', raw)
    if raw[2:7] != _ROUTE:
        raise MCReadError('Invalid response route: only connected CPU supported', raw)
    length = int.from_bytes(raw[7:9], 'little')
    if length != len(raw) - 9:
        raise MCReadError('Invalid response length (truncated or trailing bytes)', raw)
    end_code = int.from_bytes(raw[9:11], 'little')
    payload = raw[11:]
    if end_code:
        # 3E abnormal completion: error station route (5), command (2), subcommand (2).
        if len(payload) != 9 or payload[:5] != _ROUTE or payload[5:] != _READ:
            raise MCReadError(f'Malformed PLC error information; end code 0x{end_code:04X}', raw, end_code)
        raise MCReadError(f'PLC returned end code 0x{end_code:04X}', raw, end_code)
    if len(payload) != config.word_count * 2:
        raise MCReadError('Invalid read payload size for selected datatype/word count', raw, end_code)
    value = int.from_bytes(payload, 'little', signed=config.signed)
    engineering = None
    if config.scale is not None and config.offset is not None and config.unit is not None:
        engineering = value * config.scale + config.offset
        if not math.isfinite(engineering):
            raise MCReadError('Engineering conversion overflow', raw, end_code)
    return {'status': 'VALID_READ_RESPONSE', 'raw_response_hex': raw.hex(' '),
            'end_code': '0x0000', 'words': list(struct.unpack('<' + 'H' * config.word_count, payload)),
            'decoded_raw': value, 'engineering_value': engineering, 'unit': config.unit,
            'expected_raw': config.expected_raw,
            'matches_recorded_gx_value': None if config.expected_raw is None else value == config.expected_raw,
            'hardware_validation': 'REQUIRES_GX_WORKS2_CROSS_CHECK'}


@dataclass(frozen=True)
class MitsubishiMCUDPReader:
    """Reusable raw reader, NOT a normalized PLCInterface or a polling service.

    Construction/preview is offline. Each explicit read_once call sends at most
    one datagram for exactly config.device/config.datatype. The caller must hold
    current approval for each invocation; evidence strings are not security tokens.
    """

    config: MCReadConfig

    def __post_init__(self):
        if not isinstance(self.config, MCReadConfig):
            raise ValueError('config must be MCReadConfig')

    def preview(self) -> bytes:
        """Build the fixed read frame without opening a socket."""
        return build_read_request(self.config)

    def read_once(self) -> dict:
        """One approved read, one datagram, one receive, no retries or polling."""
        config = self.config
        config.require_live_evidence()  # Must precede even socket creation.
        request = self.preview()
        raw = sender = None
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(config.timeout_seconds)
                target = (config.ip, config.port)
                if sock.sendto(request, target) != len(request):
                    raise MCReadError('Incomplete UDP send', kind='INCOMPLETE_SEND')
                # Larger than any IPv4 UDP payload: never parse a silently truncated datagram.
                raw, sender = sock.recvfrom(65535)
                if sender != target:
                    raise MCReadError(f'Unexpected sender {sender!r}; expected {target!r}', raw,
                                      kind='SENDER_MISMATCH')
            if isinstance(config, MCBlockReadConfig):
                words = parse_mailbox_response(raw, count=config.word_count)
                result = dict(status='VALID_READ_RESPONSE', raw_response_hex=raw.hex(' '),
                              end_code='0x0000', words=words,
                              hardware_validation='REQUIRES_GX_WORKS2_CROSS_CHECK')
            else:
                result = parse_read_response(raw, config)
        except TimeoutError as exc:
            raise MCReadError(f'UDP timeout after {config.timeout_seconds:g}s; no validated PLC response',
                              kind='TIMEOUT', request=request) from exc
        except OSError as exc:
            raise MCReadError(f'UDP socket error: {exc}', raw, kind='SOCKET_ERROR',
                              request=request, sender=sender) from exc
        except MCReadError as exc:
            exc.request = request
            exc.sender = sender
            raise
        return {**result, 'transport': 'UDP', 'data_code': 'Binary', 'frame': '3E',
                'command': '0401/0000', 'device': config.device, 'datatype': config.datatype,
                'word_count': config.word_count, 'request_hex': request.hex(' '),
                'sender': {'ip': sender[0], 'port': sender[1]}}
