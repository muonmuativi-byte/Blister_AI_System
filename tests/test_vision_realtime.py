import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from backend import realtime
from backend.vision_observations import ObservationStore, VisionIngestConfig
from core.vision_observation import VisionObservationV0
from test_realtime import FakeWebSocket, session, wait_until, BlockingReader
from test_vision_observation import NOW, TEST_TOKEN, observation


class VisionRealtimeTests(IsolatedAsyncioTestCase):
    def store(self):
        return ObservationStore(VisionIngestConfig(True,TEST_TOKEN,'REAL'),wall_clock=lambda:NOW)

    async def test_separate_slots_coalesce_and_both_topics_make_progress(self):
        store=self.store()
        hub=realtime.SnapshotHub(reader=lambda:{'run':{'source':'SIMULATION'}},interval=60,observation_store=store)
        await hub.start()
        self.addAsyncCleanup(hub.stop)
        queue=await hub.subscribe(include_vision=True)
        await wait_until(lambda:queue.qsize()==2)
        for i in range(100):
            hub.publish_vision()
            hub.publish({'machine_sequence':i})
        self.assertEqual(queue.qsize(),2)
        first,second=await queue.get(),await queue.get()
        self.assertEqual(first['type'],'vision_observation_v0')
        self.assertEqual(second,{'machine_sequence':99})
        hub.publish({'machine_sequence':100})
        for _ in range(100): hub.publish_vision()
        self.assertEqual(await queue.get(),{'machine_sequence':100})
        self.assertEqual((await queue.get())['type'],'vision_observation_v0')

    async def test_ingest_can_publish_while_database_reader_is_blocked(self):
        reader=BlockingReader()
        store=self.store()
        hub=realtime.SnapshotHub(reader=reader,interval=60,observation_store=store)
        await hub.start()
        try:
            queue=await hub.subscribe(include_vision=True)
            await queue.get()  # initial NO_DATA
            await wait_until(reader.entered.is_set)
            store.accept(VisionObservationV0(**observation()))
            value=await asyncio.wait_for(queue.get(),.3)
            self.assertEqual(value['observation']['source'],'REAL')
            self.assertEqual(value['status'],'FRESH')
        finally:
            reader.release.set()
            await hub.stop()
        self.assertFalse(store.listeners)

    async def test_real_vision_message_and_simulation_snapshot_share_authenticated_socket(self):
        store=self.store()
        original={'as_of':NOW.isoformat(),'run':{'source':'SIMULATION'},'vision_status':{'OK':6,'NG':1}}
        hub=realtime.SnapshotHub(reader=lambda:original,interval=60,observation_store=store)
        await hub.start()
        websocket=FakeWebSocket()
        websocket.headers['sec-websocket-protocol']=realtime.VISION_SUBPROTOCOL
        websocket.app.state.snapshot_hub=hub
        with patch.object(realtime,'get_session',return_value=session()):
            task=asyncio.create_task(realtime.websocket_snapshot(websocket))
            try:
                await wait_until(lambda:original in websocket.sent)
                store.accept(VisionObservationV0(**observation()))
                await wait_until(lambda:any(x.get('observation') for x in websocket.sent))
                v=next(x for x in websocket.sent if x.get('observation'))
                self.assertEqual(v['observation']['source'],'REAL')
                self.assertIsNone(v['observation']['product_id'])
                self.assertIn(original,websocket.sent)
            finally:
                await websocket.incoming.put({'type':'websocket.disconnect'})
                await task
                await hub.stop()
        self.assertFalse(hub.subscribers)

    async def test_lifespan_creates_empty_store_on_every_restart_without_database(self):
        app=SimpleNamespace(state=SimpleNamespace())
        with patch.object(realtime,'snapshot',side_effect=AssertionError('Unexpected DB')):
            async with realtime.realtime_lifespan(app):
                prior=app.state.vision_observations
                self.assertEqual(prior.envelope()['status'],'NO_DATA')
            async with realtime.realtime_lifespan(app):
                self.assertNotEqual(prior.epoch,app.state.vision_observations.epoch)
                self.assertEqual(app.state.vision_observations.envelope()['status'],'NO_DATA')

    async def test_shutdown_signal_takes_priority_over_both_data_topics(self):
        hub=realtime.SnapshotHub(reader=lambda:{},observation_store=self.store())
        await hub.start()
        queue=await hub.subscribe(include_vision=True)
        hub.publish({'machine':'old'})
        await hub.stop()
        self.assertEqual(queue.qsize(),1)
        self.assertIsInstance(await queue.get(),realtime.SnapshotShutdown)

    async def test_offline_publisher_asgi_store_websocket_pipeline(self):
        import json
        from backend.main import app
        from vision.observation_publisher import ObservationPublisher
        from test_auth import asgi_request
        store=self.store()
        snapshot={'as_of':NOW.isoformat(),'run':{'source':'SIMULATION'},'vision_status':{'OK':6,'NG':1}}
        hub=realtime.SnapshotHub(reader=lambda:snapshot,interval=60,observation_store=store)
        previous=getattr(app.state,'vision_observations',None)
        app.state.vision_observations=store
        self.addCleanup(setattr,app.state,'vision_observations',previous)
        await hub.start()
        websocket=FakeWebSocket()
        websocket.headers['sec-websocket-protocol']=realtime.VISION_SUBPROTOCOL
        websocket.app.state.snapshot_hub=hub
        loop=asyncio.get_running_loop()
        def send(raw):
            request=asgi_request('POST','/internal/vision/observations',json.loads(raw),origin=None,
                                 extra={'authorization':'Bearer '+TEST_TOKEN})
            return asyncio.run_coroutine_threadsafe(request,loop).result(timeout=2)[0]==202
        publisher=ObservationPublisher('http://127.0.0.1:8000/internal/vision/observations',TEST_TOKEN,'REAL',send=send)
        with patch.object(realtime,'get_session',return_value=session()), patch('psycopg2.connect',side_effect=AssertionError('DB forbidden')), patch('core.product_manager.product_manager.generate_product_id',side_effect=AssertionError('Product ID forbidden')):
            task=asyncio.create_task(realtime.websocket_snapshot(websocket))
            try:
                await wait_until(lambda:snapshot in websocket.sent)
                publisher.submit(observation())
                self.assertTrue(await asyncio.to_thread(publisher.send_pending))
                await wait_until(lambda:any(x.get('observation') for x in websocket.sent))
                value=next(x for x in websocket.sent if x.get('observation'))
                self.assertEqual(value['observation']['detections'][0]['class_name'],'Blister')
                self.assertEqual(value['observation']['quality_status'],'NOT_EVALUATED')
                self.assertIsNone(value['observation']['product_id'])
                self.assertIn(snapshot,websocket.sent)
            finally:
                publisher.close()
                await websocket.incoming.put({'type':'websocket.disconnect'})
                await task
                await hub.stop()

    async def test_legacy_client_receives_only_original_snapshot_without_opt_in(self):
        store=self.store()
        store.accept(VisionObservationV0(**observation()))
        payload={'as_of':NOW.isoformat(),'run':{'source':'SIMULATION'}}
        hub=realtime.SnapshotHub(reader=lambda:payload,interval=60,observation_store=store)
        await hub.start()
        websocket=FakeWebSocket()
        websocket.app.state.snapshot_hub=hub
        with patch.object(realtime,'get_session',return_value=session()):
            task=asyncio.create_task(realtime.websocket_snapshot(websocket))
            try:
                await wait_until(lambda:bool(websocket.sent))
                hub.publish_vision()
                await asyncio.sleep(.01)
                self.assertEqual(websocket.sent,[payload])
                self.assertIsNone(websocket.subprotocol)
            finally:
                await websocket.incoming.put({'type':'websocket.disconnect'})
                await task
                await hub.stop()
