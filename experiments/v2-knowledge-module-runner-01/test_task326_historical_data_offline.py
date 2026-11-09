"""Historical DATA protocol negatives and ONE actual CLI/registered reconstruction.

No new provider/model/embedding calls. Temporary copies, never historical inputs,
carry injected faults. An honestly BLOCKED actual reconstruction is valid evidence.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import task326_historical_data as h
import task326_reconstruct as controller

E, P, ROOT = controller.E, controller.P, controller.ROOT
sys.path.insert(0,str(E))
import task321_control as c
from jev_protocol import validate

ARTIFACT = E/('task326-historical-q10-tests-' + os.environ.get('LH_HISTORICAL_TEST_BATCH','01'))


def bank(original=controller.RUN):
    query = next(q['query'] for q in h.strict(E/'preregister.json')['queries'] if q['id']=='Q10')
    return h.HistoricalDataBank(original,c.LIVE,query,c.host.g.b.ledger_digest,c.host.g.c.t.partitions,
        lambda value,body:validate(value,body,c.host.g.op.JEV_RESPONSE_OBSERVATION))


class HistoricalData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ARTIFACT.mkdir(mode=0o700,exist_ok=False)
        cls.original_before = controller.fingerprints(controller.ACTUAL)
        cls.template = bank()

    @classmethod
    def tearDownClass(cls):
        after = controller.fingerprints(controller.ACTUAL)
        controller.put(ARTIFACT,'original-bytes.json',{'equal':after == cls.original_before,'count':len(after)})
        if after != cls.original_before:raise AssertionError('historical input bytes changed')

    def fresh(self):
        value = copy.copy(self.template)
        value.used=[];value.vectors=[];value.consumed=set();value.failure=None
        value.entries=copy.deepcopy(value.entries)
        return value

    def test_wire_serialization_and_actual_digest_owner(self):
        b = self.fresh()
        for key,(body,response,origin) in b.entries.items():
            self.assertEqual(key,hashlib.sha256(json.dumps(body,ensure_ascii=False,allow_nan=False).encode()).hexdigest())
            self.assertEqual(c.host.g.b.ledger_digest(response),origin['ledger_result_object_sha256'])
            self.assertNotEqual(h.sha(controller.RUN/origin['response_file']),origin['ledger_result_object_sha256'])
        self.assertEqual(len(b.entries),9)
        self.assertEqual(sum(len(v[0]['questions']) for v in b.entries.values()),23)

    def test_exact_saved_native_data_and_duplicate_terminal_no_fallback(self):
        b=self.fresh();body,response,origin=next(iter(b.entries.values()))
        actual=b.exchange('jev',body,h.ROLE)
        self.assertEqual(actual,response);self.assertEqual(b.used[0]['id'],origin['id'])
        with self.assertRaisesRegex(h.Blocked,'duplicate-observation'):b.exchange('jev',body,h.ROLE)
        with self.assertRaises(h.Blocked):b.exchange('jev',list(b.entries.values())[1][0],h.ROLE)
        self.assertEqual(len(b.used),1)
        self.assertFalse(hasattr(b,'ledger'));self.assertFalse(hasattr(b,'http'))

    def test_foreign_query_role_model_shape_order_and_corpus_fail_closed(self):
        for fault in ('query','role','model','shape','order','corpus','kind','question'):
            with self.subTest(fault=fault):
                b=self.fresh();body=copy.deepcopy(next(iter(b.entries.values()))[0]);role=h.ROLE;kind='jev'
                if fault=='query':body['state']={'topic':'foreign-query'}
                elif fault=='role':role='active-ingestion'
                elif fault=='model':body['model']='typesafe/foreign'
                elif fault=='shape':body['unexpected']=True
                elif fault=='order':body=dict(reversed(list(body.items())))
                elif fault=='corpus':body['state']['injected_pool']=['foreign-corpus']
                elif fault=='question':body['questions']['unexpected']={'type':'bool','question':'foreign'}
                else:kind='embedding'
                with self.assertRaises(h.Blocked):b.exchange(kind,body,role)
                self.assertEqual(b.used,[])
                with self.assertRaises(h.Blocked):b.complete_review({})

    def test_original_partition_helper_is_the_only_projection(self):
        b=self.fresh();body=copy.deepcopy(next(iter(b.entries.values()))[0])
        # No synthetic answer: enlarged request fails exact inventory after ORIGINAL split.
        body['questions']={str(i):{'type':'bool','question':'fixture'} for i in range(7)}
        with patch.object(b,'partitions',wraps=c.host.g.c.t.partitions) as owner:
            with self.assertRaisesRegex(h.Blocked,'unmatched-historical-request'):b.exchange('jev',body,h.ROLE)
            owner.assert_called_once_with(body)
        self.assertEqual(b.used,[])

    def fixture(self,name):
        dest=ARTIFACT/name;dest.mkdir()
        shutil.copyfile(controller.RUN/'trial-paid.jsonl',dest/'trial-paid.jsonl')
        (dest/'responses').mkdir()
        for p in controller.RUN.glob('request-jev-*.json'):shutil.copyfile(p,dest/p.name)
        for origin in self.template.all_origins:
            shutil.copyfile(controller.RUN/origin['response_file'],dest/origin['response_file'])
        return dest

    def test_missing_tampered_foreign_ambiguous_and_object_digest_fixtures(self):
        for fault in ('missing','tampered','foreign-role','ambiguous','object-digest','pair','source'):
            with self.subTest(fault=fault):
                dest=self.fixture(fault);origin=next(iter(self.template.entries.values()))[2]
                path=dest/origin['response_file']
                if fault=='missing':path.unlink()
                elif fault=='tampered':path.write_text('{}')
                elif fault=='ambiguous':shutil.copyfile(dest/origin['request_file'],dest/'request-jev-duplicate.json')
                elif fault=='foreign-role':
                    p=dest/origin['request_file'];value=h.strict(p);value['role']='foreign';p.write_text(json.dumps(value))
                else:
                    p=dest/'trial-paid.jsonl';rows=[json.loads(s) for s in p.read_text().splitlines()]
                    if fault=='object-digest':rows[origin['done_row']-1]['sha']=h.sha(path)
                    elif fault=='source':
                        for number in (origin['reserved_row'],origin['done_row']):rows[number-1]['request']['sourceBinding']='foreign'
                    else:rows[origin['done_row']-1]['request']['role']='foreign'
                    p.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows))
                # Only fault fixture has a new trusted raw root. Production SHA stays constant.
                with patch.object(h,'LEDGER_SHA',h.sha(dest/'trial-paid.jsonl')):
                    with self.assertRaises(h.Blocked):bank(dest)

    def test_raw_frontier_and_prefix_are_immutable(self):
        dest=self.fixture('ledger-raw-tamper')
        with (dest/'trial-paid.jsonl').open('a') as f:f.write('\n')
        with self.assertRaisesRegex(h.Blocked,'ledger-raw-sha'):bank(dest)
        with patch.object(h,'PREFIX_SHA','0'*64):
            with self.assertRaisesRegex(h.Blocked,'ledger-prefix-sha'):bank()

    def test_exact_vector_cache_and_miss_model_role_dimension_no_encoder(self):
        b=self.fresh();query=b.query;model=c.host.g.x.embed.MODEL_ID
        b.vector_model=model;b.allowed_vectors={query}
        vectors=b.encode([query]);self.assertEqual(len(vectors[0]),1024)
        for fault in ('miss','model','role','dimension'):
            with self.subTest(fault=fault):
                b=self.fresh();b.vector_model=model;b.allowed_vectors={query}
                if fault=='role':
                    with self.assertRaises(h.Blocked):b.encode([query],'passage')
                    continue
                if fault=='model':b.vector_model='foreign@model'
                if fault=='miss':b.allowed_vectors.add('cache-miss');text='cache-miss'
                else:text=query
                if fault=='dimension':
                    from embedding_cache import VectorCache
                    with patch.object(VectorCache,'get',return_value=[1.0]):
                        with self.assertRaises(h.Blocked):b.encode([text])
                else:
                    with self.assertRaises(h.Blocked):b.encode([text])

    def test_source_core_and_foreign_pins_deny_without_rewriting_actual(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/'core.py';p.write_text('unchanged')
            h.verify_pins(root,{'core.py':h.sha(p)})
            with self.assertRaisesRegex(h.Blocked,'source-pin-drift'):h.verify_pins(root,{'core.py':'0'*64})
            with self.assertRaisesRegex(h.Blocked,'foreign-pin'):h.verify_pins(root,{'../foreign':'0'*64})
        old=h.strict(controller.ACTUAL/'source-manifest.json')['code_pins']
        current=h.strict(controller.LATEST/'source-manifest.json')['code_pins']
        self.assertEqual({p for p in old if old[p]!=current[p]},controller.CHANGED_CONTROL)

    def test_real_node_and_python_child_guards_deny_external_and_encoder(self):
        env={**os.environ,'TYPESAFE_BASE_URL':'http://127.0.0.1:59991','LH_HISTORICAL_PG_PORT':'59992',
             'LH_HISTORICAL_AUDIT':str(ARTIFACT/'guard-denied'),
             'PYTHONPATH':str(P/'task326-sandbox')+os.pathsep+str(P),'PYTHONDONTWRITEBYTECODE':'1',
             'LH_HISTORICAL_QUERY':'fixture-cache-miss','LH_HISTORICAL_VECTOR_SOURCE':str(ARTIFACT/'absent-cache')}
        commands=[['node','--require',str(P/'task326_child_guard.cjs'),'-e',
                   'fetch("https://openrouter.ai/api/v1/systemone").catch(()=>process.exit(7))'],
                  [sys.executable,'-c','import socket; socket.create_connection(("example.invalid",443))'],
                  [sys.executable,'-c','import embed; embed._encode(["missing"],"query")'],
                  ['node','--require',str(P/'task326_child_guard.cjs'),'-e','require("node:dns").lookup("example.invalid",()=>{})'],
                  ['node','--require',str(P/'task326_child_guard.cjs'),'-e','fetch("http://127.0.0.1:59991/sdk",{method:"POST"})'],
                  ['node','--require',str(P/'task326_child_guard.cjs'),'-e','require("node:net").connect(443,"example.invalid")'],
                  [sys.executable,'-c','import socket; socket.socket().connect(("192.0.2.1",443))'],
                  [sys.executable,'-c','from embedding_cache import VectorCache; import embed; VectorCache("/nonexistent").get(embed.MODEL_ID,"query","fixture-cache-miss")']]
        for i,cmd in enumerate(commands):
            result=subprocess.run(cmd,env=env,capture_output=True,timeout=15)
            (ARTIFACT/f'guard-{i}.stderr').write_bytes(result.stderr)
            self.assertNotEqual(result.returncode,0)
        self.assertEqual(len(list(ARTIFACT.glob('guard-denied.*'))),len(commands))
        with h.local_sockets(lambda:set()):
            with socket.socket() as sock:
                with self.assertRaises(h.Blocked):sock.connect(('127.0.0.1',59991))

    def test_scoped_registered_port_restores_on_success_and_error(self):
        owner=c.host.g.c.t;original=owner.subprocess
        auth=h.strict(E/'task313/control.json')['auth']
        for fail in (False,True):
            with self.subTest(fail=fail):
                try:
                    with h.registered_data_port(owner,ARTIFACT,auth,59992,vector_source=controller.RUN/'cache'):
                        self.assertIsNot(owner.subprocess,original)
                        with self.assertRaises(h.Blocked):owner.subprocess.run(['foreign'])
                        if fail:raise RuntimeError('fixture-error')
                except RuntimeError:self.assertTrue(fail)
                self.assertIs(owner.subprocess,original)

    def test_z_actual_cli_original_registered_q10_no_mock_authority(self):
        out=E/('task326-historical-q10-' + os.environ.get('LH_HISTORICAL_TEST_BATCH','01'))
        result=subprocess.run([sys.executable,str(P/'task326_reconstruct.py'),'--output',str(out)],
            cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(P)},
            capture_output=True,timeout=300)
        (ARTIFACT/'actual-cli.stdout').write_bytes(result.stdout);(ARTIFACT/'actual-cli.stderr').write_bytes(result.stderr)
        manifest=h.strict(out/'reconstruction-manifest.json')
        self.assertIn(manifest['status'],('RECONSTRUCTED','BLOCKED'))
        self.assertEqual(result.returncode,0 if manifest['status']=='RECONSTRUCTED' else 2)
        self.assertTrue(all(manifest['immutable_checks'].values()))
        self.assertFalse(manifest['real_authority_issued']);self.assertFalse(manifest['original10_complete'])
        self.assertEqual(manifest['external_calls'],0);self.assertEqual(manifest['new_cost'],'0')
        # Missing evidence/core/corpus drift must not masquerade as a tested path.
        self.assertTrue(manifest['old10297_authenticated'],manifest.get('error'))
        self.assertTrue((out/'relay.json').exists(),manifest.get('error'))
        self.assertTrue(h.strict(out/'relay.json')['server_closed'])
        self.assertTrue(h.strict(out/'session-cleanup.json')['disposed'])
        self.assertTrue(all(v.get('container_absent',True) for v in manifest['cleanup']))
        self.assertEqual(manifest['corpus_before'],h.SNAPSHOT)
        self.assertEqual(manifest['corpus_after'],h.SNAPSHOT)
        if manifest['status']=='BLOCKED':
            self.assertIsNotNone(manifest['error'])
        else:
            self.assertEqual(manifest['result']['actual_args']['question'],self.template.query)
            self.assertTrue(manifest['used'])
            self.assertEqual(len(manifest['context_passage_vectors']),22)
            self.assertEqual({v['key'] for v in manifest['context_passage_vectors']},
                             {v['key'] for v in h.strict(out/'context-cache-origins.json')})
            self.assertTrue(any(v['text']==self.template.query for v in manifest['query_vectors']))
            self.assertEqual(len(h.strict(out/'Q10-public.json')['collection_stats']['seen']),22)


    def test_corpus_mismatch_and_missing_vector_source_are_blocked(self):
        with self.assertRaisesRegex(h.Blocked,'corpus-snapshot-drift'):
            controller.verify_corpus({'foreign':'corpus'},lambda _:h.SNAPSHOT)
        with self.assertRaisesRegex(h.Blocked,'corpus-snapshot-drift'):
            controller.verify_corpus({str(i):[] for i in range(44)},lambda _:'wrong')

    def test_registered_blocked_and_error_cleanup_on_real_owned_restore(self):
        for fault in ('blocked','error'):
            with self.subTest(fault=fault):
                out=E/('task326-historical-q10-' + os.environ.get('LH_HISTORICAL_TEST_BATCH','01') + '-' + fault)
                def reject(b,kind,body,role):
                    if fault=='blocked':b.block('unmatched-historical-request-fixture',body_sha=h.body_sha(body))
                    raise RuntimeError('injected-DATA-port-error-no-provider')
                # Owned fault injection only, not a production execute bypass or mock result.
                with patch.object(h.HistoricalDataBank,'exchange',reject):
                    result=controller.run(out)
                self.assertEqual(result['status'],'BLOCKED')
                self.assertEqual(result['used'],[])
                relay=h.strict(out/'relay.json')
                self.assertTrue(any(v['path']=='/v1/systemone' for v in relay['requests']),result['error'])
                self.assertTrue(any(('unmatched-historical-request-fixture' if fault=='blocked' else 'injected-DATA-port-error-no-provider') in v['message'] for v in relay['errors']),relay['errors'])
                self.assertTrue(all(result['immutable_checks'].values()))
                self.assertEqual(result['corpus_before'],h.SNAPSHOT)
                self.assertEqual(result['corpus_after'],h.SNAPSHOT)
                self.assertTrue(h.strict(out/'relay.json')['server_closed'])
                self.assertTrue(h.strict(out/'session-cleanup.json')['disposed'])
                self.assertEqual(len([v for v in result['cleanup'] if v.get('container_absent')]),2)
                self.assertEqual(result['external_calls'],0)

if __name__=='__main__':unittest.main()
