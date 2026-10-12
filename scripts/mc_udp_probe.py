"""Standalone MC 3E UDP word-read CLI; offline preview by default.

The reusable transport is gateway.plc.mc_udp; no .env or runtime services loaded.
Protocol evidence and live approval procedure: Documentation/MC_UDP_PROBE.md.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

from gateway.plc.mc_udp import (
    MCReadConfig as ProbeConfig,
    MCReadError as ProbeError,
    MitsubishiMCUDPReader,
    build_read_request,
    parse_read_response,  # Preserve the original probe's offline parser API.
)


def read_once(config: ProbeConfig) -> dict:
    """Compatibility entry point; the shared reader enforces evidence before I/O."""
    return MitsubishiMCUDPReader(config).read_once()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, help='JSON config with reviewed device and evidence')
    parser.add_argument('--live', action='store_true', help='Send ONE read only after separate user approval')
    args = parser.parse_args(argv)
    try:
        config = ProbeConfig(**json.loads(Path(args.config).read_text(encoding='utf-8-sig')))
        preview = {'mode': 'LIVE_SINGLE_READ' if args.live else 'OFFLINE_PREVIEW',
                   'config': asdict(config), 'transport': 'UDP', 'data_code': 'Binary',
                   'frame': '3E', 'command': '0401/0000', 'word_count': config.word_count,
                   'max_attempts': 1, 'request_hex': build_read_request(config).hex(' ')}
        print(json.dumps(preview, ensure_ascii=False, allow_nan=False), flush=True)
        if not args.live:
            return 0
        result = read_once(config)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
        return 0 if result['matches_recorded_gx_value'] else 3
    except ProbeError as exc:
        print(json.dumps({'status': 'READ_FAILED', 'error': str(exc),
                          'error_kind': exc.kind,
                          'request_hex': None if exc.request is None else exc.request.hex(' '),
                          'sender': None if exc.sender is None else {'ip': exc.sender[0], 'port': exc.sender[1]},
                          'raw_response_hex': None if exc.raw is None else exc.raw.hex(' '),
                          'end_code': None if exc.end_code is None else f'0x{exc.end_code:04X}',
                          'decoded_raw': None}))
        return 1
    except (ValueError, TypeError, OSError) as exc:
        print(json.dumps({'status': 'CONFIGURATION_ERROR', 'error': str(exc)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
