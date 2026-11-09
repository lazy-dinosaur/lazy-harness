"""Zero-egress regression for Task314's inherited native transport bootstrap."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / '.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/task314_host.py'
spec = importlib.util.spec_from_file_location('task314_bootstrap_test_host', ENTRY)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
INGEST_BROKER = h.g.x.Broker
EMBED_BROKER = h.g.b.Broker


class BeforeNetwork(Exception):
    pass


class FakeBase:
    def __init__(self, control, prices, raw, carry, source, guards):
        self.prices = prices
        self.ledger = SimpleNamespace(cash_limit=0, caps={})
        self.new = {key: 0 for key in ('sdk', 'jev_http', 'logical', 'embedding_post', 'embedding_inputs')}


class NativeBootstrap(unittest.TestCase):
    def setUp(self):
        self.stack = h.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.dict(h.g.x.__dict__, {}))
        self.stack.enter_context(patch.dict(h.g.b.__dict__, {}))
        self.stack.enter_context(patch.object(h.g.x, 'Broker', FakeBase))
        self.stack.enter_context(patch.object(h.g.op, 'fetch_price', return_value=(SimpleNamespace(observed=time.time()), {})))
        self.stack.enter_context(patch.object(h.g.b, 'put', return_value=None))
        self.stack.enter_context(patch.object(h.shutil, 'copytree', return_value=None))
        self.stack.enter_context(patch.object(h.bound, 'ObservationBank', return_value=object()))
        self.out = Path(self.stack.enter_context(tempfile.TemporaryDirectory(prefix='task314-bootstrap-')))
        self.approval = SimpleNamespace(code_pins={}, cash_limit=1.0)
        self.authority = SimpleNamespace(physical_end=time.time()+3600, write_end=time.time()+900)
        self.expected = {**h.load(h.E/'preregister.json'), 'new_caps': h.bound.CAPS}

    def construct(self):
        return h.native_broker(self.out, self.approval, self.authority)

    def test_initializes_both_current_transport_manifests(self):
        h.g.x.M = {'stale': 'ingest'}
        h.g.b.M = {'stale': 'synthetic benchmark'}
        self.construct()
        self.assertEqual(h.g.x.M, self.expected)
        self.assertEqual(h.g.b.M, self.expected)
        self.assertIsNot(h.g.x.M, h.g.b.M)
        self.assertIsNot(h.g.x.M['new_caps'], h.bound.CAPS)

    def capture_request(self, call):
        captured = []
        def before_network(*args, **kwargs):
            captured.append((args, kwargs))
            raise BeforeNetwork()
        with patch.object(h.g.x.c, 'Request', side_effect=before_network):
            with self.assertRaises(BeforeNetwork):
                call()
        self.assertEqual(len(captured), 1)
        args = captured[0][0]
        self.assertEqual(args[7], h.g.x.c.digest(self.expected))
        return args

    def test_actual_jev_request_reaches_constructor_not_missing_global(self):
        self.construct()
        body = {'model': h.g.op.JEV, 'questions': [{'id': 'fixture-only'}]}
        fake = SimpleNamespace(prices={h.g.op.JEV: SimpleNamespace(observed=time.time())})
        args = self.capture_request(lambda: INGEST_BROKER.exchange(fake, 'jev', body, 'active-ingestion'))
        self.assertEqual(args[:4], ('jev', 'jev', h.g.op.JEV, 'active-ingestion'))
        self.assertEqual(args[5], 1)

    def test_actual_embedding_request_binds_current_not_benchmark_manifest(self):
        self.construct()
        body = {'model': h.g.op.EMBED, 'input': ['fixture only, never sent']}
        args = self.capture_request(lambda: EMBED_BROKER.exchange(SimpleNamespace(), 'embedding', body, 'query'))
        self.assertEqual(args[:4], ('embedding', 'openrouter', h.g.op.EMBED, 'query'))
        self.assertEqual(args[6], h.g.x.c.digest(body['input']))
    def test_committed_mode_actor_always_uses_fresh_native_transport(self):
        self.approval.complete_recovery={'OFFLINE':True};self.authority.active='actor'
        with patch.object(FakeBase,'http',return_value='fresh-native',create=True) as native:
            broker=self.construct()
            broker.bank=SimpleNamespace(jev=lambda body:self.fail('old observation cannot replace fresh actor'))
            self.assertEqual(broker.http(SimpleNamespace(data=b'{}')),'fresh-native')
            native.assert_called_once()
    def test_default_observation_DATA_transport_remains_unchanged(self):
        broker=self.construct();self.authority.active='complete'
        broker.bank=SimpleNamespace(jev=lambda body:{'body':{'OFFLINE':'old exact DATA'}})
        self.assertEqual(broker.http(SimpleNamespace(data=b'{}')).read(),b'{"OFFLINE": "old exact DATA"}')


if __name__ == '__main__':
    unittest.main()
