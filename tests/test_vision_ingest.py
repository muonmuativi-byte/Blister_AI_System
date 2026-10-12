"""Real ASGI routing with offline session/store doubles; no live server."""
import asyncio
import json
import os
from datetime import timedelta
from unittest import TestCase
from unittest.mock import patch
from backend.main import app
from backend.vision_observations import ObservationStore, VisionIngestConfig
from database.auth import InvalidSession
from test_auth import asgi_request
from test_realtime import session
from test_vision_observation import NOW, TEST_TOKEN, observation


class VisionIngestTests(TestCase):
    def setUp(self):
        self.runner=asyncio.Runner()
        self.runner.get_loop()
        self.addCleanup(self.runner.close)
        self.time=0.0
        self.store=ObservationStore(VisionIngestConfig(True,TEST_TOKEN,'REAL'),
                                    clock=lambda:self.time,wall_clock=lambda:NOW)
        self.old=getattr(app.state,'vision_observations',None)
        app.state.vision_observations=self.store
        self.addCleanup(setattr,app.state,'vision_observations',self.old)
        for name in ('psycopg2.connect','socket.socket.connect','database.products.record_inspection',
                     'core.product_manager.product_manager.generate_product_id'):
            self.enterContext(patch(name,side_effect=AssertionError('Forbidden side effect')))

    def post(self, data=None, token=TEST_TOKEN, **extra):
        return self.runner.run(asgi_request('POST','/internal/vision/observations',
                observation() if data is None else data,origin=None,
                extra={'authorization':'Bearer '+token,**extra}))

    def test_default_disabled_and_enabled_config_guard(self):
        self.store.config=VisionIngestConfig()
        self.assertEqual(self.post()[0],503)
        with patch.dict(os.environ,{},clear=True):
            self.assertFalse(VisionIngestConfig.from_environment().enabled)
        for env in ({'BLISTER_VISION_INGEST_ENABLED':'yes'},
                    {'BLISTER_VISION_INGEST_ENABLED':'true'},
                    {'BLISTER_VISION_INGEST_ENABLED':'true','WEB_CONCURRENCY':'2'}):
            with patch.dict(os.environ,env,clear=True),self.assertRaises(ValueError):
                VisionIngestConfig.from_environment()
        with patch.dict(os.environ,{'BLISTER_VISION_INGEST_ENABLED':'true'},clear=True), patch('backend.vision_observations.WEB_ORIGIN','https://public.example'), self.assertRaises(ValueError):
            VisionIngestConfig.from_environment()

    def test_authorized_ingest_and_both_browser_roles_read(self):
        status,data,_=self.post()
        self.assertEqual(status,202)
        self.assertEqual(data,{'status':'ACCEPTED','revision':1})
        for role in ('OBSERVER','MANAGER'):
            with patch('backend.auth.get_session',return_value=session(role)):
                status,data,_=self.runner.run(asgi_request('GET','/vision/observation'))
            self.assertEqual(status,200)
            self.assertEqual(data['observation']['source'],'REAL')
            self.assertIsNone(data['observation']['product_id'])
            self.assertNotIn(TEST_TOKEN,json.dumps(data))

    def test_invalid_credential_or_anonymous_read(self):
        self.assertEqual(self.post(token='wrong')[0],401)
        self.assertEqual(self.post(token='')[0],401)
        with patch('backend.auth.get_session',side_effect=InvalidSession):
            self.assertEqual(self.runner.run(asgi_request('GET','/vision/observation'))[0],401)
        self.assertIsNone(self.store.latest)

    def test_browser_cookie_origin_proxy_requests_refused(self):
        for headers in ({'cookie':'session=anything'},{'origin':'http://127.0.0.1:8000'},
                        {'x-forwarded-for':'127.0.0.1'},{'cf-connecting-ip':'127.0.0.1'}):
            self.assertEqual(self.post(**headers)[0],403)
        self.assertIsNone(self.store.latest)

    def test_payload_limit_schema_content_type_and_rate(self):
        self.assertEqual(self.post({'extra':'x'*65537})[0],413)
        self.time+=1
        self.assertEqual(self.post(observation(product_id='fake'))[0],422)
        self.time+=1
        self.assertEqual(self.post(**{'content-type':'text/plain'})[0],415)
        self.assertEqual(self.post()[0],202)
        self.assertEqual(self.post()[0],429)
        self.time+=1
        self.assertEqual(self.post()[0],409)

    def test_schema_error_does_not_echo_input_and_real_coexists_with_simulation_snapshot(self):
        self.assertEqual(self.post(observation(source='SIMULATION'))[0],422)
        self.time+=1
        _,body,_=self.post(observation(camera_id=TEST_TOKEN, quality_status='OK'))
        self.assertNotIn(TEST_TOKEN,json.dumps(body))
        from database.service import empty_snapshot
        simulated=empty_snapshot()
        simulated['run']={'source':'SIMULATION'}
        self.time+=1
        self.assertEqual(self.post()[0],202)
        with patch('backend.auth.get_session',return_value=session()),patch('backend.main.snapshot',return_value=simulated):
            _,body,_=self.runner.run(asgi_request('GET','/snapshot'))
        self.assertEqual(body,simulated | {'as_of':simulated['as_of'].isoformat()})
        self.assertEqual(self.store.latest.source,'REAL')
