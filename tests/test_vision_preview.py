"""Offline ASGI image transport tests; JPEG header fixture is not camera evidence."""
import asyncio
import json
import struct
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from backend.main import app
from backend.vision_observations import ObservationStore, VisionIngestConfig
from backend.vision_preview import preview_state, BoundedPreviewResponse, canonical_preview_state
from core.vision_observation import VisionObservationV0
from database.auth import InvalidSession
from test_realtime import session
from test_vision_observation import NOW, TEST_TOKEN, observation
from vision.preview_protocol import MEDIA_TYPE, MAX_PACKET, jpeg_dimensions, pack_preview, unpack_preview
from vision.observation_publisher import ObservationPublisher


def jpeg(width=960, height=720):
    # Minimal structural fixture. Real OpenCV encode/decode is verified separately without camera.
    return b'\xff\xd8\xff\xc0'+struct.pack('>HBHHB', 8,8,height,width,1)+b'\xff\xda\x00\x02payload\xff\xd9'


async def request(path, body=b'', *, method='GET', headers=None, query=b''):
    heads={'host':'127.0.0.1:8000', 'x-scada-preview':'1', **(headers or {})}
    scope={'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':method,'scheme':'http',
           'path':path,'raw_path':path.encode(),'query_string':query,'root_path':'',
           'headers':[(k.encode(),v.encode()) for k,v in heads.items()],
           'client':('127.0.0.1',12345),'server':('127.0.0.1',8000)}
    sent=[]
    async def receive(): return {'type':'http.request','body':body,'more_body':False}
    async def send(message): sent.append(message)
    await app(scope,receive,send)
    head=next(x for x in sent if x['type']=='http.response.start')
    return head['status'],b''.join(x.get('body',b'') for x in sent),dict(head['headers'])


class PreviewTests(TestCase):
    def setUp(self):
        self.runner=asyncio.Runner();self.runner.get_loop();self.addCleanup(self.runner.close)
        self.t=0.0
        self.store=ObservationStore(VisionIngestConfig(True,TEST_TOKEN,'REAL'),clock=lambda:self.t,wall_clock=lambda:NOW+timedelta(seconds=self.t))
        self.enterContext(patch.object(app.state,'vision_observations',self.store,create=True))
        self.enterContext(patch('backend.vision_preview.canonical_preview_state', return_value=None))
        self.auth=self.enterContext(patch('backend.auth.get_session',return_value=session()))
        for name in ('psycopg2.connect','socket.socket.connect','database.products.record_inspection','core.product_manager.product_manager.generate_product_id'):
            self.enterContext(patch(name,side_effect=AssertionError('Forbidden side effect')))

    def post(self, value=None, image=None, **headers):
        body=pack_preview(observation() if value is None else value, jpeg() if image is None else image)
        return self.runner.run(request('/internal/vision/preview',body,method='POST',headers={
            'authorization':'Bearer '+TEST_TOKEN,'content-type':MEDIA_TYPE,**headers}))

    def get(self, **headers):
        return self.runner.run(request('/vision/preview',headers=headers))

    def test_packet_bounds_geometry_and_untrusted_jpeg(self):
        value=observation();packet=pack_preview(value,jpeg())
        self.assertEqual(unpack_preview(packet),(value,jpeg()))
        self.assertEqual(jpeg_dimensions(jpeg()),(960,720))
        for data in (b'bad',jpeg(961),jpeg(height=721),b'\xff\xd8'+b'x'*600000+b'\xff\xd9'):
            with self.assertRaises(ValueError): jpeg_dimensions(data)
        for data in (b'123',b'x'*(MAX_PACKET+1),struct.pack('>I',70000)+b'1234'):
            with self.assertRaises(ValueError): unpack_preview(data)

    def test_authenticated_round_trip_for_both_roles_and_no_cache(self):
        self.assertEqual(self.post()[0],202)
        for role in ('OBSERVER','MANAGER'):
            self.auth.return_value=session(role);self.t+=.25
            code,raw,headers=self.get()
            self.assertEqual(code,200);self.assertEqual(headers[b'cache-control'],b'no-store')
            state,image=unpack_preview(raw)
            self.assertEqual(state['status'],'LIVE');self.assertEqual(image,jpeg())
            o=state['envelope']['observation']
            self.assertIsNone(o['product_id']);self.assertEqual(o['quality_status'],'NOT_EVALUATED')
            self.assertEqual(o['detections'][0]['confidence'],.85)
            self.assertNotIn(TEST_TOKEN.encode(),raw)

    def test_canonical_preview_uses_current_camera_owner_file(self):
        root=Path('.runtime/canonical_runtime/tests')/'canonical-preview'
        preview=root/'previews'/'12345678-1234-1234-1234-123456789abc-1.jpg'
        preview.parent.mkdir(parents=True,exist_ok=True);preview.write_bytes(jpeg())
        value={'schema_version':'canonical-runtime/v1','runtime_session_id':'12345678-1234-1234-1234-123456789abc',
          'generated_at_utc':NOW.isoformat(),'source':'REAL_LIVE','camera':{'status':'STREAMING','frame_id':'7','fps':30.0,'inference_ms':80.0,
          'model':{'profile':'V1_BLISTER_POCKET','sha256':'a'*64},'provenance':{'camera_clock_id':'Basler-real'},
          'preview':{'status':'LIVE','revision':1,'file_name':preview.name,'observed_at_utc':NOW.isoformat(),
          'width_px':1280,'height_px':960,'detections':[{'class_name':'Blister','confidence':.9,
          'bbox_xyxy_px':[10.,20.,110.,220.],'center_px':[60.,120.]}]}}}
        envelope={'type':'phase09e_observability','as_of':NOW.isoformat(),'status':'FRESH','age_seconds':.1,
                  'stale_after_seconds':3.0,'integration':value,'reason':None}
        with patch('backend.vision_preview.STATUS_PATH',root/'active_status.json'), \
             patch('backend.vision_preview.load_integration_status',return_value=envelope):
            state,image=canonical_preview_state()
        self.assertEqual(state['status'],'LIVE');self.assertEqual(image,jpeg())
        self.assertEqual(state['envelope']['observation']['detection_count'],1)
        self.assertEqual(state['envelope']['observation']['source'],'REAL')

    def test_disabled_wrong_token_browser_proxy_and_public_origin_refused(self):
        self.assertEqual(self.post(authorization='Bearer wrong')[0],401)
        for h in ({'cookie':'browser'},{'origin':'http://127.0.0.1:8000'},{'x-forwarded-for':'127.0.0.1'}):
            self.assertEqual(self.post(**h)[0],403)
        self.store.config=VisionIngestConfig()
        self.assertEqual(self.post()[0],503)
        for h in ({'x-scada-preview':'0'},{'sec-fetch-site':'cross-site'},{'origin':'https://evil.invalid'},{'cf-connecting-ip':'x'}):
            self.assertEqual(self.get(**h)[0],403)
        with patch('backend.vision_preview.WEB_ORIGIN','https://public.invalid'):
            self.assertEqual(self.get()[0],403)

    def test_session_revocation_checked_on_every_image_read(self):
        self.assertEqual(self.post()[0],202);self.assertEqual(self.get()[0],200)
        self.auth.side_effect=InvalidSession
        self.assertEqual(self.get()[0],401)

    def test_no_data_zero_detection_error_offline_and_stale(self):
        self.assertEqual(json.loads(self.get()[1])['status'],'NO_DATA')
        value=observation(detection_status='NOT_DETECTED',detection_count=0,detections=[])
        self.assertEqual(self.post(value)[0],202)
        self.t=.25
        state,_=unpack_preview(self.get()[1]);self.assertEqual(state['envelope']['observation']['detection_count'],0)
        self.t=6
        self.assertEqual(json.loads(self.get()[1])['status'],'STALE')
        for inference in (True,False):
            self.t+=1
            value=observation(observed_at=(NOW+timedelta(seconds=self.t)).isoformat(),
                              camera_status='STREAMING' if inference else 'OFFLINE',
                              detection_status='ERROR' if inference else 'NOT_AVAILABLE',detection_count=None,detections=None,
                              error={'code':'INFERENCE_FAILED' if inference else 'CAMERA_UNAVAILABLE'})
            self.store.accept(VisionObservationV0(**value))
            self.assertIsNone(self.store.preview)
            self.assertEqual(json.loads(self.get()[1])['status'],'ERROR' if inference else 'OFFLINE')

    def test_invalid_update_does_not_replace_pair_or_renew_freshness(self):
        self.assertEqual(self.post()[0],202)
        before=(self.store.revision,self.store.received,self.store.preview)
        self.t=1
        self.assertEqual(self.post()[0],409)
        self.t=2
        self.assertEqual(self.post(observation(quality_status='OK'))[0],422)
        self.t=3
        self.assertEqual(self.post(image=jpeg(320,240))[0],422)
        self.assertEqual((self.store.revision,self.store.received,self.store.preview),before)

    def test_rate_viewer_limit_and_expired_leases(self):
        self.assertEqual(self.post()[0],202);self.assertEqual(self.post()[0],429)
        principal=session()
        for i in range(4):
            self.auth.return_value=replace(principal,id=str(i))
            self.assertEqual(self.get()[0],200)
        self.assertEqual(self.get()[0],200)  # Bounded two-request jitter allowance.
        code,_,headers=self.get()
        self.assertEqual(code,429);self.assertEqual(headers[b'x-preview-reason'],b'RATE_LIMIT')
        self.assertEqual(headers[b'retry-after'],b'1')
        self.auth.return_value=replace(principal,id='fifth')
        code,_,headers=self.get()
        self.assertEqual(code,429);self.assertEqual(headers[b'x-preview-reason'],b'VIEWER_LIMIT')
        self.assertEqual(headers[b'retry-after'],b'5')
        self.assertEqual(len(self.store.preview_viewers),4)
        self.t=6;self.assertEqual(self.get()[0],200)
        self.assertEqual(len(self.store.preview_viewers),1)

    def test_backend_restart_and_metadata_only_update_never_reuse_old_image(self):
        self.post();old_epoch=self.store.epoch
        self.t=1
        self.store.accept(VisionObservationV0(**observation(observed_at=(NOW+timedelta(seconds=1)).isoformat())))
        self.assertIsNone(self.store.preview);self.assertEqual(preview_state(self.store)['status'],'NO_DATA')
        fresh=ObservationStore()
        self.assertNotEqual(fresh.epoch,old_epoch);self.assertIsNone(fresh.preview)
        self.assertEqual(preview_state(fresh)['status'],'NO_DATA')

    def test_busy_ingest_and_oversized_payload(self):
        self.store.ingest_busy=True;self.assertEqual(self.post()[0],429);self.store.ingest_busy=False
        status,_,_=self.runner.run(request('/internal/vision/preview',b'x'*(MAX_PACKET+1),method='POST',headers={
            'authorization':'Bearer '+TEST_TOKEN,'content-type':MEDIA_TYPE}))
        self.assertEqual(status,413);self.assertFalse(self.store.ingest_busy);self.assertIsNone(self.store.preview)

    def test_slow_viewer_does_not_block_ingest_and_sends_are_bounded(self):
        async def scenario():
            started=asyncio.Event();release=asyncio.Event()
            async def send(message):
                if message['type']=='http.response.body': started.set();await release.wait()
            async def receive(): return {'type':'http.disconnect'}
            response=BoundedPreviewResponse(self.store,b'old-packet')
            task=asyncio.create_task(response({'type':'http'},receive,send));await asyncio.wait_for(started.wait(),1)
            try:
                self.assertEqual(self.store.preview_sends,1)
                self.store.accept(VisionObservationV0(**observation()))
                self.assertEqual(self.store.revision,1)
                self.store.preview_sends=4
                sent=[]
                async def collect(message): sent.append(message)
                await BoundedPreviewResponse(self.store,b'new')({'type':'http'},receive,collect)
                self.assertEqual(sent[0]['status'],429)
                headers=dict(sent[0]['headers'])
                self.assertEqual(headers[b'x-preview-reason'],b'BUSY')
                self.assertEqual(headers[b'retry-after'],b'1')
                self.assertEqual(headers[b'cache-control'],b'no-store')
                self.store.preview_sends=1
            finally:
                release.set();await task
            self.assertEqual(self.store.preview_sends,0)
        self.runner.run(scenario())

    def test_publisher_latest_packet_pairs_metadata_and_image_without_network_on_submit(self):
        sent=[]
        publisher=ObservationPublisher('http://127.0.0.1:8000/internal/vision/observations',TEST_TOKEN,'REAL',send=lambda raw:sent.append(raw) or True)
        self.addCleanup(publisher.close)
        for i in range(10): publisher.submit(observation(fps=float(i)),jpeg())
        self.assertFalse(sent);self.assertTrue(publisher.send_pending());self.assertEqual(len(sent),1)
        metadata,image=unpack_preview(sent[0]);self.assertEqual(metadata['sequence'],9);self.assertEqual(metadata['fps'],9)
        self.assertEqual(image,jpeg());self.assertIsNone(publisher._pending)

    def test_preview_http_uses_service_credential_only_and_correct_media_route(self):
        from unittest.mock import Mock
        publisher=ObservationPublisher('http://127.0.0.1:8000/internal/vision/observations',TEST_TOKEN,'REAL')
        self.addCleanup(publisher.close)
        response=Mock();response.__enter__=Mock(return_value=Mock(status=202));response.__exit__=Mock(return_value=False)
        opener=Mock();opener.open.return_value=response
        publisher.submit(observation(),jpeg())
        with patch('vision.observation_publisher.build_opener',return_value=opener):
            self.assertTrue(publisher.send_pending())
        req=opener.open.call_args.args[0]
        self.assertEqual(req.full_url,'http://127.0.0.1:8000/internal/vision/preview')
        self.assertEqual(req.get_header('Content-type'),MEDIA_TYPE)
        self.assertEqual(req.get_header('Authorization'),'Bearer '+TEST_TOKEN)
        self.assertEqual(opener.open.call_args.kwargs['timeout'],1)
        self.assertIsNone(req.get_header('Cookie'))
        value,_=unpack_preview(req.data)
        self.assertEqual(value['source'],'REAL')


    def test_coordinated_8_and_10_fps_allow_arrival_jitter_without_429_loop(self):
        for fps in (8,10,5):
            # A rate change is startup configuration, so test each mode with a fresh store.
            self.store=ObservationStore(VisionIngestConfig(True,TEST_TOKEN,'REAL',preview_fps=fps),
                                        clock=lambda:self.t,wall_clock=lambda:NOW+timedelta(seconds=self.t))
            app.state.vision_observations=self.store
            for i in range(16):
                self.t += (1/fps) + (.01 if i%2 else -.01)
                value=observation(observed_at=(NOW+timedelta(seconds=self.t)).isoformat())
                code,_,headers=self.post(value)
                self.assertEqual(code,202)
                self.assertIn(b'server-timing',headers)
                code,_,headers=self.get()
                self.assertEqual(code,200)
                self.assertEqual(int(headers[b'x-preview-interval-ms']),round(1000/fps))
            # No unlimited same-time requests, even in the fastest mode.
            self.assertEqual(self.get()[0],200)
            self.assertEqual(self.get()[0],429)
            self.assertEqual(self.post(value)[0],429)

    def test_get_jitter_burst_is_bounded_and_refills_at_configured_fps(self):
        # Alternating 5/245 ms arrivals at 8 FPS fail the old 100 ms minimum gap.
        self.store.config=VisionIngestConfig(True,TEST_TOKEN,'REAL',preview_fps=8)
        for i in range(80):
            self.t=i/8 + (.07 if i%2==0 else -.05)
            self.assertEqual(self.get()[0],200)
        self.assertEqual(self.get()[0],429)
        self.t+=1
        self.assertEqual([self.get()[0] for _ in range(6)],[200,200,429,429,429,429])
        self.t+=.125
        self.assertEqual(self.get()[0],200)
        self.assertEqual(self.get()[0],429)

    def test_two_tabs_share_one_session_budget_without_bypassing_auth_or_viewer_limit(self):
        self.store.config=VisionIngestConfig(True,TEST_TOKEN,'REAL',preview_fps=8)
        accepted=0;limited=0
        for tick in range(33):
            self.t=tick/8
            for tab in range(2):
                # Two browser tabs send the same authenticated session; no per-tab bypass key.
                code,_,headers=self.get()
                if code==200:accepted+=1
                else:
                    self.assertEqual(code,429)
                    self.assertEqual(headers[b'x-preview-reason'],b'RATE_LIMIT')
                    limited+=1
            self.assertLessEqual(accepted,2+8*self.t)
        self.assertEqual(accepted,34);self.assertEqual(limited,32)
        self.assertEqual(len(self.store.preview_viewers),1)
        self.assertEqual(self.auth.call_count,66)  # Authentication also runs on denied reads.
        for i in range(3):
            self.auth.return_value=replace(session(),id=f'other-{i}')
            self.assertEqual(self.get()[0],200)
        self.auth.return_value=replace(session(),id='fifth')
        self.assertEqual(self.get()[0],429)
        self.auth.side_effect=InvalidSession
        self.assertEqual(self.get()[0],401)

    def test_preview_rate_configuration_fails_closed(self):
        for fps in (0,11,float('inf'),float('nan')):
            with self.assertRaises(ValueError):VisionIngestConfig(True,TEST_TOKEN,'REAL',preview_fps=fps)

    def test_default_five_fps_continuous_ingest_get_pair_and_producer_expiry(self):
        from vision.basler_bridge import BaslerBridge
        from vision.preview_protocol import DEFAULT_PREVIEW_FPS
        publisher=ObservationPublisher('http://127.0.0.1:8000/internal/vision/observations',TEST_TOKEN,'REAL')
        self.addCleanup(publisher.close)
        self.assertEqual(DEFAULT_PREVIEW_FPS,5)
        self.assertEqual(self.store.config.preview_fps,5)
        self.assertEqual(publisher.interval,.2)
        self.assertEqual(BaslerBridge(publisher).interval,.2)
        for tick in range(300):
            self.t=tick*.2
            value=observation(observed_at=(NOW+timedelta(seconds=self.t)).isoformat(),fps=float(tick),
                              producer_session_id=publisher.session_id,sequence=tick)
            image=jpeg().replace(b'payload',f'frame-{tick}'.encode())
            self.assertEqual(self.post(value,image)[0],202)
            code,raw,headers=self.get();self.assertEqual(code,200)
            self.assertEqual(headers[b'x-preview-interval-ms'],b'200')
            packet,pixels=unpack_preview(raw)
            self.assertEqual(packet['status'],'LIVE');self.assertEqual(packet['envelope']['revision'],tick+1)
            self.assertEqual(packet['envelope']['observation']['fps'],float(tick));self.assertEqual(pixels,image)
            self.assertEqual(packet['envelope']['observation']['quality_status'],'NOT_EVALUATED')
        self.t+=5.01
        self.assertEqual(json.loads(self.get()[1])['status'],'STALE')

    def test_cloudflare_tunnel_preview_allowed(self):
        self.assertEqual(self.post()[0], 202)
        from core.settings import WEB_HOST
        origin = f"https://{WEB_HOST}.trycloudflare.com"
        with patch("backend.vision_preview.WEB_ORIGIN", origin):
            code, raw, headers = self.runner.run(request("/vision/preview", headers={
                "host": WEB_HOST,
                "x-scada-preview": "1",
                "sec-fetch-site": "same-origin",
                "origin": origin,
                "cf-connecting-ip": "198.51.100.2",
                "x-forwarded-for": "198.51.100.2"
            }))
            self.assertEqual(code, 200)
            state, image = unpack_preview(raw)
            self.assertEqual(state["status"], "LIVE")
