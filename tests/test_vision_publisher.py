"""Publisher tests use a fake sender. Never execute Basler/YOLO or model loading."""
import importlib
import json
import sys
from unittest import TestCase
from unittest.mock import patch
from vision.observation_publisher import ObservationPublisher
from test_vision_observation import TEST_TOKEN, observation

URL='http://127.0.0.1:8000/internal/vision/observations'


class PublisherTests(TestCase):
    def setUp(self):
        self.time=0.0
        self.sent=[]
        self.publisher=ObservationPublisher(URL,TEST_TOKEN,'REAL',send=lambda raw:self.sent.append(json.loads(raw)) or True,
                                              clock=lambda:self.time)
        self.addCleanup(self.publisher.close)

    def test_latest_only_and_no_network_on_submit(self):
        self.publisher.submit(observation(frame_id='old'))
        self.publisher.submit(observation(frame_id='new'))
        self.assertEqual(self.sent,[])
        self.assertTrue(self.publisher.send_pending())
        self.assertEqual(len(self.sent),1)
        self.assertEqual((self.sent[0]['frame_id'],self.sent[0]['sequence']),('new',1))
        self.assertIsNone(self.sent[0]['product_id'])
        self.assertFalse(self.publisher.send_pending())

    def test_rate_backoff_and_failed_item_not_replayed(self):
        self.publisher._send=lambda raw:False
        self.publisher.submit(observation())
        self.publisher.send_pending()
        self.time=100
        self.publisher._send=lambda raw:self.sent.append(raw) or True
        self.assertFalse(self.publisher.send_pending())
        self.assertEqual(self.sent,[])
        self.publisher.submit(observation())
        self.assertTrue(self.publisher.send_pending())
        self.publisher.submit(observation())
        self.assertFalse(self.publisher.send_pending())
        self.time+=.21
        self.assertTrue(self.publisher.send_pending())

    def test_url_token_source_and_identity_guards(self):
        for url in ('http://example.com/internal/vision/observations','https://127.0.0.1/internal/vision/observations',
                    URL+'?token=bad','http://127.0.0.1/other','bad'):
            with self.assertRaises(ValueError): ObservationPublisher(url,TEST_TOKEN,'REAL')
        for values in (observation(source='SIMULATION'),observation(product_id='fake'),observation(fps=float('nan'))):
            with self.assertRaises(ValueError): self.publisher.submit(values)

    def test_import_and_construction_have_no_network_or_hardware_import(self):
        before=set(sys.modules)
        with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('Unexpected HTTP')) as network:
            import vision.observation_publisher as module
            importlib.reload(module)
            module.ObservationPublisher(URL,TEST_TOKEN,'REAL').close()
        network.assert_not_called()
        self.assertFalse(any(n.split('.')[0] in ('pypylon','ultralytics','torch','cv2') for n in set(sys.modules)-before))

    def test_http_uses_timeout_no_proxy_no_redirect_and_never_returns_secret(self):
        from vision.observation_publisher import NoRedirect
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,None,None,'http://evil.invalid'))
        with patch('vision.observation_publisher.build_opener') as build:
            build.return_value.open.return_value.__enter__.return_value.status=202
            self.assertTrue(self.publisher._http_send(b'{}'))
            req=build.return_value.open.call_args.args[0]
            self.assertEqual(req.get_header('Authorization'),'Bearer '+TEST_TOKEN)
            self.assertEqual(build.return_value.open.call_args.kwargs['timeout'],1.0)
            self.assertEqual(build.call_args.args[0].proxies,{})

    def test_closed_publisher_rejects_submit_start(self):
        self.publisher.close()
        with self.assertRaises(RuntimeError): self.publisher.submit(observation())
        with self.assertRaises(RuntimeError): self.publisher.start()


    def test_success_cadence_uses_start_time_not_post_completion(self):
        def send(raw):
            self.time += .030
            return True
        self.publisher._send = send
        self.publisher.submit(observation())
        self.assertTrue(self.publisher.send_pending())
        self.assertAlmostEqual(self.publisher.next_send, .2)
        self.time = .199
        self.publisher.submit(observation())
        self.assertFalse(self.publisher.send_pending())
        self.time = .2
        self.assertTrue(self.publisher.send_pending())

    def test_slow_post_keeps_only_newest_pending_frame_and_no_completion_delay(self):
        def slow_send(raw):
            self.publisher.submit(observation(frame_id='discarded'))
            self.publisher.submit(observation(frame_id='newest'))
            self.time += .5
            return True
        self.publisher._send = slow_send
        self.publisher.submit(observation(frame_id='first'))
        self.assertTrue(self.publisher.send_pending())
        self.assertEqual(self.publisher.next_send, .5)
        self.assertEqual(json.loads(self.publisher._pending)['frame_id'], 'newest')
        self.publisher._send = lambda raw:self.sent.append(json.loads(raw)) or True
        self.assertTrue(self.publisher.send_pending())
        self.assertEqual([x['frame_id'] for x in self.sent], ['newest'])
        self.assertIsNone(self.publisher._pending)

    def test_429_honors_retry_after_without_replaying_failed_frame(self):
        from urllib.error import HTTPError
        self.publisher._send = lambda raw: (_ for _ in ()).throw(HTTPError(URL,429,'limited',{'Retry-After':'2'},None))
        self.publisher.submit(observation())
        self.assertFalse(self.publisher.send_pending())
        self.assertEqual(self.publisher.next_send,2)
        self.publisher.submit(observation(frame_id='latest'))
        self.time=1.99
        self.assertFalse(self.publisher.send_pending())
        self.time=2
        self.publisher._send=lambda raw:self.sent.append(json.loads(raw)) or True
        self.assertTrue(self.publisher.send_pending())
        self.assertEqual(self.sent[0]['frame_id'],'latest')

    def test_bounded_rate_config_and_numeric_diagnostics(self):
        from vision.preview_protocol import PreviewTiming
        from io import StringIO
        for fps in (0,11,float('nan')):
            with self.assertRaises(ValueError):ObservationPublisher(URL,TEST_TOKEN,'REAL',max_fps=fps)
        timing=PreviewTiming('test',enabled=True,clock=lambda:self.time)
        output=StringIO()
        with patch('sys.stdout',output):
            for i in range(100):timing.record(http_ms=10,accepted=1)
            self.assertEqual(output.getvalue(),'')
            self.time=10;timing.record(http_ms=20,accepted=0)
        report=json.loads(output.getvalue().split(' ',1)[1])
        self.assertEqual(report['samples'],101);self.assertEqual(report['sums']['accepted'],100)
        self.assertEqual(report['maxima']['http_ms'],20)
        self.assertNotIn(TEST_TOKEN,output.getvalue());self.assertEqual(timing.count,0)
