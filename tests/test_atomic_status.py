import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from core.atomic_status import (ATOMIC_TIMING_STAGES, AtomicJSONPublisher,
                                AtomicPublishError, atomic_write_json,
                                read_json_bounded)


class AtomicStatusTests(unittest.TestCase):
    def test_ephemeral_atomic_publication_skips_fsync_but_remains_complete(self):
        path=Path('.runtime/atomic-tests')/uuid4().hex/'active.json'
        publisher=AtomicJSONPublisher(path)
        try:
            with patch('core.atomic_status.os.fsync',side_effect=AssertionError('fsync')):
                timing=publisher.publish({'state':'RUNNING'},context={
                    'durability':'ATOMIC_EPHEMERAL','publication_reason':'PER_FRAME_ROUTINE'})
            self.assertEqual(json.loads(path.read_text()),{'state':'RUNNING'})
            self.assertEqual(timing['stages_ms']['FSYNC'],0.0)
            self.assertEqual(timing['durability'],'ATOMIC_EPHEMERAL')
        finally:
            publisher.close()
    def folder(self):
        path = Path('.runtime/canonical_runtime/tests') / uuid4().hex
        path.mkdir(parents=True)
        return path

    def test_concurrent_readers_never_observe_truncated_json(self):
        path = self.folder()/'active_status.json'
        publisher = AtomicJSONPublisher(path)
        publisher.publish({'revision': 0, 'payload': 'x'*20000})
        stop = threading.Event(); errors = []
        def reader():
            while not stop.is_set():
                try: read_json_bounded(path)
                except Exception as exc: errors.append(exc); stop.set()
                time.sleep(.001)
        readers = [threading.Thread(target=reader) for _ in range(6)]
        for worker in readers: worker.start()
        for revision in range(50): publisher.publish({'revision': revision, 'payload': 'y'*20000})
        stop.set()
        for worker in readers: worker.join()
        publisher.close()
        self.assertEqual(errors, [])

    def test_second_authoritative_writer_is_rejected_and_lock_recovers(self):
        path = self.folder()/'active_status.json'
        first = AtomicJSONPublisher(path)
        with self.assertRaisesRegex(RuntimeError, 'already owns'):
            AtomicJSONPublisher(path)
        first.close()
        third = AtomicJSONPublisher(path); third.close()

    def test_interrupted_replace_preserves_previous_complete_file(self):
        path = self.folder()/'active_status.json'
        publisher = AtomicJSONPublisher(path, retries=0)
        publisher.publish({'revision': 1})
        error = PermissionError('denied'); error.winerror = 5
        with patch('core.atomic_status.os.replace', side_effect=error), \
                self.assertRaises(AtomicPublishError) as raised:
            publisher.publish({'revision': 2}, context=dict(
                path_type='GLOBAL_ACTIVE_STATUS', runtime_session_id='runtime-error'))
        self.assertFalse(raised.exception.diagnostics['success'])
        self.assertEqual(raised.exception.diagnostics['errors'][0]['winerror'], 5)
        self.assertEqual(raised.exception.diagnostics['runtime_session_id'], 'runtime-error')
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'revision': 1})
        self.assertEqual(list(path.parent.glob('.active_status.json.*.tmp')), [])
        publisher.close()

    def test_windows_sharing_violation_retries_then_recovers(self):
        path = self.folder()/'active_status.json'
        publisher = AtomicJSONPublisher(path, retries=2, retry_delay=.005)
        real_replace = os.replace
        error = PermissionError('sharing'); error.winerror = 32
        attempts = iter((error, error, None))
        def flaky(source, destination):
            result = next(attempts)
            if result is not None: raise result
            return real_replace(source, destination)
        with patch('core.atomic_status.os.replace', side_effect=flaky) as replace:
            timing = publisher.publish({'revision': 7}, context=dict(
                publisher_identity='CANONICAL_GLOBAL_STATUS',
                path_type='GLOBAL_ACTIVE_STATUS', runtime_session_id='runtime-1',
                vision_session_id='vision-1', frame_id='7'))
        self.assertEqual(replace.call_count, 3)
        self.assertEqual((timing['attempt_count'], timing['retry_count']), (3, 2))
        self.assertEqual([row['winerror'] for row in timing['errors']], [32, 32])
        self.assertEqual(timing['path_type'], 'GLOBAL_ACTIVE_STATUS')
        self.assertGreaterEqual(timing['stages_ms']['RETRY_WAIT'], 10)
        self.assertTrue(timing['success'])
        self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['revision'], 7)
        publisher.close()

    def test_nontransient_permission_error_is_not_retried(self):
        path = self.folder()/'active_status.json'
        publisher = AtomicJSONPublisher(path, retries=5, retry_delay=0)
        error = PermissionError('acl'); error.winerror = 1314
        with patch('core.atomic_status.os.replace', side_effect=error) as replace, self.assertRaises(AtomicPublishError):
            publisher.publish({'revision': 1})
        self.assertEqual(replace.call_count, 1)
        publisher.close()

    def test_global_and_session_paths_return_independent_substage_timings(self):
        folder = self.folder()
        publisher = AtomicJSONPublisher(folder/'active_status.json')
        global_timing = publisher.publish({'revision': 1}, context=dict(
            publisher_identity='CANONICAL_GLOBAL_STATUS',
            path_type='GLOBAL_ACTIVE_STATUS', runtime_session_id='runtime-A',
            vision_session_id='vision-A', frame_id='11'))
        session_timing = atomic_write_json(folder/'latest_status.json', {'revision': 1},
            context=dict(publisher_identity='CANONICAL_SESSION_STATUS',
                         path_type='SESSION_LATEST_STATUS',
                         runtime_session_id='runtime-A',
                         vision_session_id='vision-A', frame_id='11'))
        publisher.close()
        self.assertEqual(global_timing['path_type'], 'GLOBAL_ACTIVE_STATUS')
        self.assertEqual(session_timing['path_type'], 'SESSION_LATEST_STATUS')
        for result in (global_timing, session_timing):
            self.assertEqual(set(result['stages_ms']), set(ATOMIC_TIMING_STAGES))
            self.assertTrue(result['success'])
            self.assertEqual(result['attempt_count'], 1)
            self.assertGreater(result['payload_bytes'], 0)
            self.assertGreaterEqual(result['stages_ms']['JSON_SERIALIZATION'], 0)
            self.assertGreaterEqual(result['stages_ms']['TEMP_FILE_CREATE'], 0)
            self.assertGreaterEqual(result['stages_ms']['TEMP_FILE_WRITE'], 0)
            self.assertGreaterEqual(result['stages_ms']['FLUSH'], 0)
            self.assertGreaterEqual(result['stages_ms']['FSYNC'], 0)
            self.assertGreaterEqual(result['stages_ms']['ATOMIC_REPLACE'], 0)
            self.assertGreaterEqual(result['stages_ms']['TOTAL_ATOMIC_PUBLICATION'], 0)

    def test_slow_fsync_is_attributed_without_partial_json(self):
        path = self.folder()/'active_status.json'
        publisher = AtomicJSONPublisher(path)
        real_fsync = os.fsync
        def slow_fsync(fd):
            time.sleep(.03)
            return real_fsync(fd)
        with patch('core.atomic_status.os.fsync', side_effect=slow_fsync):
            timing = publisher.publish({'revision': 9, 'payload': 'z'*5000},
                context={'path_type': 'GLOBAL_ACTIVE_STATUS'})
        publisher.close()
        self.assertGreaterEqual(timing['stages_ms']['FSYNC'], 25)
        self.assertGreaterEqual(timing['stages_ms']['TOTAL_ATOMIC_PUBLICATION'], 25)
        self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['revision'], 9)


if __name__ == '__main__': unittest.main()
