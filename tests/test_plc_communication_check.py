import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch,MagicMock
from uuid import uuid4
from gateway.plc.mc_udp import MCBlockReadConfig,MitsubishiMCUDPReader,MCReadError,_ROUTE
from scripts.plc_communication_check import run


class CommunicationTests(unittest.TestCase):
    def config(self,count=16,approval='operator'):
        return MCBlockReadConfig('192.168.0.10',5040,'D1100','uint16',count=count,
            readback_evidence='fixture',active_open_setting_evidence='fixture',user_approval=approval)

    def test_block_response_uses_existing_transport_and_only_0401(self):
        words=list(range(16));body=b'\0\0'+struct.pack('<16H',*words)
        response=b'\xd0\0'+_ROUTE+struct.pack('<H',len(body))+body
        reader=MitsubishiMCUDPReader(self.config());packet=reader.preview()
        with patch('gateway.plc.mc_udp.socket.socket') as factory:
            sock=factory.return_value.__enter__.return_value
            sock.sendto.return_value=len(packet);sock.recvfrom.return_value=(response,('192.168.0.10',5040))
            r=reader.read_once()
            self.assertEqual(r['words'],words);self.assertEqual(r['end_code'],'0x0000')
            self.assertEqual(packet[11:15],bytes.fromhex('01 04 00 00'))
            self.assertEqual(packet[19:21],b'\x10\0')
            factory.return_value.__exit__.assert_called_once()

    def test_missing_approval_blocks_before_socket(self):
        with patch('gateway.plc.mc_udp.socket.socket',side_effect=AssertionError('no network')):
            with self.assertRaises(ValueError):MitsubishiMCUDPReader(self.config(approval='')).read_once()

    def test_count_and_raw_semantics(self):
        for n in (0,65,True):
            with self.assertRaises(ValueError):self.config(n)
        with self.assertRaises(ValueError):MCBlockReadConfig('192.168.0.10',5040,'D1100','int32',count=16)

    def test_dry_run_four_ranges_and_scratch_unallocated(self):
        root=Path('.runtime/plc_communication_check/tests')/uuid4().hex
        with patch('socket.socket',side_effect=AssertionError('no network')):
            r=run(root/'read');self.assertEqual([x['word_count'] for x in r['rows']],[2,16,4,4])
            self.assertTrue(all(x['words'] is None for x in r['rows']))
            s=run(root/'scratch',scratch=True)
            self.assertEqual(s['write_allowlist'],[]);self.assertIsNone(s['mc_1401_frame'])
            with self.assertRaises(ValueError):run(root/'deny',live=True,approved=True,scratch=True)

    def test_failed_read_preserves_raw_endcode_and_stops(self):
        root=Path('.runtime/plc_communication_check/tests')/uuid4().hex
        exc=MCReadError('fixture PLC error',b'fixture',0xC051)
        with patch.object(MitsubishiMCUDPReader,'read_once',side_effect=exc) as mock:
            r=run(root,live=True,approved=True)
        self.assertEqual(mock.call_count,1);self.assertEqual(r['status'],'READ_FAILED')
        row=json.loads((root/'reads.jsonl').read_text())
        self.assertEqual(row['end_code'],'0xC051');self.assertEqual(row['raw_response_hex'],b'fixture'.hex(' '))


if __name__=='__main__':unittest.main()
