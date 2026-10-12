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


def build_read_request(config: MCReadConfig) -> bytes:
    # SH-080008-AB Appendix 7, binary 3E example; D code per SH-080811ENG-Y 5.1.2.
    # Timer 0010 is ignored by the built-in CPU (5.1.3); socket timeout is mandatory.
    body = (bytes.fromhex('10 00') + _READ + config.address.to_bytes(3, 'little')
            + b'\xa8' + struct.pack('<H', config.word_count))
    return b'\x50\x00' + _ROUTE + struct.pack('<H', len(body)) + body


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
