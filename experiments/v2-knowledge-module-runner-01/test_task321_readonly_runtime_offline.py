"""Behavior tests for executable READ/native adapter. No native network/grant."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import task321_readonly_closeout as ro
from task321_readonly_runtime import ReadOnlyFacade, NativeFinancialInvariant
import test_task321_readonly_closeout_offline as grant_fixture


class ReadLifecycle(unittest.TestCase):
    # Reuse synthetic external-FD fixture, not a native/Parent signing capability.
    setUp=grant_fixture.ReadOnlyGrant.setUp
    tearDown=grant_fixture.ReadOnlyGrant.tearDown
    sign=grant_fixture.ReadOnlyGrant.sign
    approval=grant_fixture.ReadOnlyGrant.approval
    def fixture(self):
        scope=ro.ReadOnlyScope(self.approval())
        finance=[]
        facade=ReadOnlyFacade(scope,lambda b,inflight:finance.append(inflight))
        class Broker:
            def __init__(self): self.new=dict(ro.BASELINE);self.calls=[]
            def exchange(self,kind,body,role):
                if kind=='jev' and len(body['questions'])>3:
                    keys=list(body['questions'])
                    return [self.exchange(kind,{'questions':{k:body['questions'][k] for k in keys[i:i+3]}},role) for i in range(0,len(keys),3)]
                self.calls.append((kind,body))
                delta=facade.project(kind,body)
                for k,n in delta.items():self.new[k]+=n
                # Normal broker.current() during a legitimate in-flight reservation.
                facade.final_read_check()
                return 'native-response'
        broker=Broker();facade.attach(broker)
        return scope,facade,broker,finance

    def test_split_leaves_not_double_counted_and_actual_deltas_synchronized(self):
        scope,facade,b,finance=self.fixture()
        b.exchange('jev',{'questions':{str(i):{} for i in range(8)}},'READ')
        self.assertEqual(len(b.calls),3)
        self.assertEqual(scope.requests,3)
        self.assertEqual(scope.counters['jev_http'],121)
        self.assertEqual(scope.counters['logical'],260)
        self.assertIn(True,finance);self.assertFalse(finance[-1])
        self.assertEqual(facade.write_end,scope.approval.expires)
        for name in ('effect','perform','rebind','active','bind_pipeline'):self.assertFalse(hasattr(facade,name))

    def test_pre_callback_limits_reset_unknown_expiry_and_drift(self):
        for mode in ('limit','reset','unknown','expiry','snapshot','pins','sdk'):
            with self.subTest(mode=mode):
                scope,facade,b,_=self.fixture()
                kind='jev';body={'questions':{'q':{}}}
                if mode=='limit':
                    scope.account({'logical':648});b.new.update(scope.counters)
                elif mode=='reset':b.new['jev_http']-=1
                elif mode=='unknown':scope.unknown=True
                elif mode=='expiry':
                    from dataclasses import replace
                    scope.approval=replace(scope.approval,expires=int(time.time())-1)
                elif mode=='snapshot':scope.snapshot_check=lambda:'bad';scope.expected_snapshot='right'
                elif mode=='pins':scope.pin_check=lambda:(_ for _ in ()).throw(ValueError('pipeline tamper'))
                else:kind='sdk'
                with self.assertRaises(ValueError):b.exchange(kind,body,'READ')
                self.assertEqual(b.calls,[])

    def test_failure_and_post_callback_financial_hold_never_retry(self):
        scope,facade,b,_=self.fixture()
        def financial(b,inflight):
            if b and b.calls and not inflight:raise ValueError('terminal UNKNOWN or USD liability')
        facade._financial_check=financial
        with self.assertRaisesRegex(ValueError,'liability'):b.exchange('embedding',{'input':['q']},'query')
        self.assertTrue(scope.unknown)
        with self.assertRaisesRegex(ValueError,'UNKNOWN'):b.exchange('embedding',{'input':['q']},'query')
        self.assertEqual(len(b.calls),1)


class NativeMoney(unittest.TestCase):
    def test_inflight_reservation_not_terminal_unknown_but_exit_unknown_is_hold(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as td:
            old=[{'id':'old','state':'reserved'}]
            raw=(json.dumps(old[0])+'\n').encode();Path(td,'trial-paid.jsonl').write_bytes(raw)
            money=NativeFinancialInvariant(td,raw,lambda *_:({},'.4'))
            req={'body':'actual-request'}
            b=SimpleNamespace(ledger=SimpleNamespace(rows=old+[{'id':'new','state':'reserved','request':req}]),
                stopped=False,current_request=req,carry=1)
            money(b,True)
            with self.assertRaisesRegex(ValueError,'UNKNOWN'):money(b,False)
            b.current_request={'body':'different'}
            with self.assertRaisesRegex(ValueError,'UNKNOWN'):money(b,True)
            b.ledger.rows.append({'id':'new','state':'done'});b.current_request=None
            money(b,False)
            b.stopped=True
            with self.assertRaisesRegex(ValueError,'failure'):money(b,False)
            b.stopped=False;money.totals=lambda *_:({},'1.000001')
            with self.assertRaisesRegex(ValueError,'USD1'):money(b,False)
            money.totals=lambda *_:({},'.4')
            b.ledger.rows[0]={'id':'old','state':'done'}
            with self.assertRaisesRegex(ValueError,'semantic'):money(b,False)


class ExecuteStartup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[2]
        cls.root=root
        cls.e=root/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01'
        spec=importlib.util.spec_from_file_location('task321_control_test',cls.e/'task321_control.py')
        cls.c=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.c)

    def test_real_execute_rejects_unsigned_before_owned_resource_or_callback(self):
        # Real CLI startup (not source string checks); missing grant cannot restore,
        # construct native transport, reserve run-once or invoke any READ callback.
        c=self.c
        with tempfile.TemporaryDirectory(dir=self.root/'.local') as td:
            out=Path(td);old=c.load(self.e/'task321-15/packet.json')
            src={'code_pins':{'does-not-exist':'a'*64}}
            data={'data_pins':{'does-not-exist':'b'*64}}
            exe={'execute_available':True,'purpose':ro.PURPOSE,'caps':ro.READ_CAPS,'business_effects':False,
                 'dynamic_grant_fields':['issued','expires'],'max_physical_seconds':3600,
                 'reviewer':'ParentMain independent reviewer','run_dir':str((out/'execute-once').relative_to(self.root))}
            manifests={'source-manifest.json':src,'data-manifest.json':data,'execution-manifest.json':exe}
            for name,value in manifests.items():(out/name).write_text(json.dumps(value))
            packet={**old,'manifests':{n:c.sha(out/n) for n in manifests}}
            p=out/'packet.json';p.write_text(json.dumps(packet))
            template=c.grant_template(p,packet,src,data,exe)
            (out/'review-handoff.json').write_text(json.dumps({'execute_available':True,'grant_body':template}))
            grant=os.memfd_create('unsigned-fixture');key=os.memfd_create('fixture-key')
            os.write(grant,json.dumps({'body':{**template,'issued':int(time.time()),'expires':int(time.time())+300},'mac':'0'*64}).encode());os.lseek(grant,0,0)
            os.write(key,b'k'*32)
            try:
                with patch.object(c.host,'owned_pg') as pg,patch.object(c.host,'native_broker') as broker:
                    with self.assertRaisesRegex(ValueError,'signature'):c.execute(p,grant,key)
                    pg.assert_not_called();broker.assert_not_called()
                self.assertFalse((out/'execute-once').exists())
            finally:os.close(grant);os.close(key)

    def test_signed_startup_tamper_rejects_before_any_native_or_owned_callback(self):
        import hashlib,hmac
        c=self.c
        for variant in ('root','code','data','pipeline','state','manifest','missing-signature','run-dir'):
            with self.subTest(variant=variant),tempfile.TemporaryDirectory(dir=self.root/'.local') as td:
                out=Path(td)
                required=(Path(c.__file__),c.P/'task321_readonly_closeout.py',c.P/'task321_readonly_runtime.py',c.E/'task314_host.py',c.P/'task314_pipeline.py')
                src={'code_pins':{str(p.relative_to(self.root)):c.sha(p) for p in required}}
                fixture=out/'data';fixture.write_text('frozen')
                data={'data_pins':{str(fixture.relative_to(self.root)):c.sha(fixture)}}
                exe={'execute_available':True,'purpose':ro.PURPOSE,'caps':ro.READ_CAPS,'business_effects':False,
                    'dynamic_grant_fields':['issued','expires'],'max_physical_seconds':3600,
                    'reviewer':'ParentMain independent reviewer','run_dir':str((out/'execute-once').relative_to(self.root))}
                if variant in ('code','pipeline'):
                    target=Path(c.__file__) if variant=='code' else c.P/'task314_pipeline.py'
                    src['code_pins'][str(target.relative_to(self.root))]='0'*64
                if variant=='run-dir':exe['run_dir']=str((out/'arbitrary-replay').relative_to(self.root))
                manifests={'source-manifest.json':src,'data-manifest.json':data,'execution-manifest.json':exe}
                for n,v in manifests.items():(out/n).write_text(json.dumps(v))
                packet={**c.load(self.e/'task321-15/packet.json'),'manifests':{n:c.sha(out/n) for n in manifests}}
                if variant=='state':packet['old_final_snapshot']='0'*64
                p=out/'packet.json';p.write_text(json.dumps(packet))
                template=c.grant_template(p,packet,src,data,exe)
                (out/'review-handoff.json').write_text(json.dumps({'execute_available':True,'grant_body':template}))
                body={**template,'issued':int(time.time()),'expires':int(time.time())+300}
                if variant=='root':body['target_root']='/another-host'
                envelope={'body':body,'mac':hmac.new(b'k'*32,ro.canonical(body).encode(),hashlib.sha256).hexdigest()}
                if variant=='missing-signature':del envelope['mac']
                if variant=='data':fixture.write_text('TAMPER')
                if variant=='manifest':(out/'data-manifest.json').write_text('{}')
                grant=os.memfd_create('synthetic-grant');key=os.memfd_create('synthetic-key')
                os.write(grant,json.dumps(envelope).encode());os.lseek(grant,0,0);os.write(key,b'k'*32)
                try:
                    with patch.object(c,'ACTUAL_READ_RUN',out/'TEST-ONLY-no-consumed-read'), patch.object(c.host,'owned_pg') as pg,patch.object(c.host,'native_broker') as broker:
                        with self.assertRaises(ValueError):c.execute(p,grant,key)
                        pg.assert_not_called();broker.assert_not_called()
                    self.assertFalse((out/'execute-once').exists())
                finally:os.close(grant);os.close(key)


    def test_actual_authentication_fresh_complete_10297_once_per_boundary(self):
        from collections import Counter
        c=self.c
        pins=c.load(c.OLD_PACKET/'source-manifest.json')['pins']
        expected={c.ROOT/p for p in pins}
        self.assertEqual(len(expected),10297)
        original=ro.sha_file
        before=c.private_fingerprint()
        # Spy the actual cryptographic traversal, not source text or a fake verifier.
        for _ in range(2):
            seen=Counter()
            def observe(path):
                p=Path(path)
                if p in expected: seen[p]+=1
                return original(path)
            with c.host.bind_no_egress(),patch.object(ro,'sha_file',observe):
                result=c.authenticate_old()
            self.assertTrue(result['old_mac_valid'] and result['generic_mac_valid'])
            self.assertEqual(seen,Counter({p:1 for p in expected}))
            self.assertEqual(len(result['final_edges']),4)
        self.assertEqual(before,c.private_fingerprint())
        # Fault-injection at the LAST real pin: all old files remain mandatory;
        # no historical file is edited/deleted to create these negative cases.
        last=c.ROOT/next(reversed(pins))
        for failure in ('missing','drift'):
            def fault(path):
                if Path(path)==last:
                    if failure=='missing': raise FileNotFoundError('injected last historical pin missing')
                    return '0'*64
                return original(path)
            with patch.object(ro,'sha_file',fault),self.assertRaises((ValueError,FileNotFoundError)):
                c.authenticate_old()
        # The old public inspector must STILL perform full verification itself.
        with c.host.bind_no_egress():
            _,_,report=c.inspect_old_packet()
        self.assertEqual(report,{'count':10297,'missing':[],'drift':[]})

    def test_consumed_actual_read_denies_before_any_owned_or_native_callback(self):
        c=self.c
        self.assertTrue(c.ACTUAL_READ_RUN.is_dir())
        with patch.object(c.host,'owned_pg') as pg,patch.object(c.host,'native_broker') as broker:
            with self.assertRaisesRegex(ValueError,'LIVE-NOT-READY.*consumed'):
                c.deny_consumed_read()
            pg.assert_not_called();broker.assert_not_called()
        # A reservation is already ambiguous/consumed, even without final receipts.
        with tempfile.TemporaryDirectory() as td,patch.object(c,'ACTUAL_READ_RUN',Path(td)):
            with self.assertRaisesRegex(ValueError,'consumed'):c.deny_consumed_read()


class RegisteredDeadline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ExecuteStartup.setUpClass()

    def fixture(self, now=100, expires=3700):
        from types import SimpleNamespace
        from unittest.mock import Mock
        clock=[now]
        original=SimpleNamespace(run=Mock(return_value='ok'),sentinel=object())
        owner=SimpleNamespace(E=Path('/original'),subprocess=original)
        approval=SimpleNamespace(issued=100,expires=expires)
        auth={'runtimePath':'/sdk/dist/runtime/index.js'}
        return owner,original,approval,auth,clock

    def test_exact_command_env_forwarding_and_all_ports_restored(self):
        import subprocess
        from task321_readonly_runtime import registered_read_deadline,registered_probe_command
        global_run=subprocess.run
        for outcome in ('success','error','timeout'):
            with self.subTest(outcome=outcome):
                owner,original,ap,auth,clock=self.fixture()
                cmd=registered_probe_command(owner,Path('/output'),auth)
                env={'TOKEN':'SYNTHETIC-NOT-SECRET'}
                if outcome=='error':original.run.side_effect=RuntimeError('fake child error')
                if outcome=='timeout':original.run.side_effect=subprocess.TimeoutExpired(cmd,3570)
                try:
                    with registered_read_deadline(owner,ap,Path('/output'),auth,lambda:None,clock=lambda:clock[0]):
                        self.assertIs(subprocess.run,global_run)
                        self.assertIs(owner.subprocess.sentinel,original.sentinel)
                        value=owner.subprocess.run(cmd,env=env,cwd='/root',capture_output=True,timeout=1100)
                        self.assertEqual(value,'ok')
                except (RuntimeError,subprocess.TimeoutExpired):
                    self.assertNotEqual(outcome,'success')
                self.assertIs(owner.subprocess,original)
                self.assertIs(subprocess.run,global_run)
                args,kw=original.run.call_args
                self.assertIs(args[0],cmd);self.assertIs(kw['env'],env)
                self.assertEqual(kw,dict(env=env,cwd='/root',capture_output=True,timeout=3570))
                self.assertEqual((ap.issued,ap.expires),(100,3700))

    def test_other_subprocess_calls_unchanged(self):
        from task321_readonly_runtime import registered_read_deadline,registered_probe_command
        owner,original,ap,auth,clock=self.fixture()
        cmd=registered_probe_command(owner,Path('/output'),auth)
        with registered_read_deadline(owner,ap,Path('/output'),auth,
                lambda:(_ for _ in ()).throw(AssertionError('must not check unrelated command'))):
            for other in (['docker','inspect'],cmd[:-1]+['different-sdk'],['node','other-probe.mjs']):
                env={'a':'b'}
                owner.subprocess.run(other,env=env,timeout=1100,capture_output=True)
                args,kw=original.run.call_args
                self.assertIs(args[0],other);self.assertIs(kw['env'],env)
                self.assertEqual(kw['timeout'],1100)
        self.assertIs(owner.subprocess,original)

    def test_fresh_clock_after_check_expiry_and_insufficient_no_launch(self):
        from task321_readonly_runtime import registered_read_deadline,registered_probe_command
        for now in (3700,3701,3699.5,3670,3669.5,99,float('nan'),float('inf'),-float('inf')):
            owner,original,ap,auth,clock=self.fixture(now=now)
            with registered_read_deadline(owner,ap,Path('/output'),auth,lambda:None,clock=lambda:clock[0]):
                with self.assertRaisesRegex(ValueError,'expired/insufficient'):
                    owner.subprocess.run(registered_probe_command(owner,Path('/output'),auth),timeout=1100)
            original.run.assert_not_called();self.assertIs(owner.subprocess,original)
        owner,original,ap,auth,clock=self.fixture()
        def check():clock[0]=600  # Checks can take real time; do not use stale remaining.
        with registered_read_deadline(owner,ap,Path('/output'),auth,check,clock=lambda:clock[0]):
            owner.subprocess.run(registered_probe_command(owner,Path('/output'),auth),timeout=1100)
        self.assertEqual(original.run.call_args.kwargs['timeout'],3070)
        self.assertEqual(clock[0]+3070+30,ap.expires)

    def test_actual_original_wrapper_fake_slow_full_ten_not_capped_at_1100(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        from task321_readonly_runtime import registered_read_deadline,registered_probe_command
        c=ExecuteStartup.c;owner=c.host.g.c.t
        auth=c.load(c.E/'task313/control.json')['auth']
        queries=c.load(c.E/'preregister.json')['queries']
        clock=[100];ap=SimpleNamespace(issued=100,expires=3700);launches=[]
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)
            def fake_run(cmd,**kw):
                launches.append((cmd,kw))
                for q in queries:clock[0]+=120  # simulated 10*120s, no real/model calls
                self.assertGreater(clock[0]-100,1100)
                self.assertLessEqual(clock[0],ap.expires)
                self.assertLess(clock[0]-100,kw['timeout'])
                return SimpleNamespace(returncode=0,stdout=b'fake child',stderr=b'')
            original=SimpleNamespace(run=Mock(side_effect=fake_run))
            global_port=owner.subprocess
            with c.host.bind_no_egress(),patch.object(owner,'OUT',out),patch.object(owner,'subprocess',original):
                with registered_read_deadline(owner,ap,out,auth,lambda:None,clock=lambda:clock[0]):
                    owner.registered('TEST-ONLY-dsn',object(),auth,queries)
                self.assertIs(owner.subprocess,original)
            self.assertIs(owner.subprocess,global_port)
            self.assertEqual(len(launches),1)
            cmd,kw=launches[0]
            self.assertEqual(cmd,registered_probe_command(owner,out,auth))
            self.assertEqual(kw['timeout'],3570)
            self.assertEqual(100+kw['timeout']+30,ap.expires)
            self.assertEqual(kw['env']['LH_KNOWLEDGE_DB_URL'],'TEST-ONLY-dsn')
            self.assertEqual(kw['env']['LH_EMBED_MODEL'],owner.op.EMBED)
            self.assertEqual(kw['env']['LH_JEV_MODEL'],owner.op.JEV)
            self.assertEqual(c.load(out/'probe-config.json')['queries'],[{'id':q['id'],'query':q['query']} for q in queries])
            self.assertTrue(c.load(out/'relay.json')['server_closed'])
            self.assertEqual(c.load(out/'relay.json')['requests'],[])
            self.assertEqual(c.load(out/'registered-process.json')['exit'],0)

    def test_exact_one_second_work_boundary_and_nonfinite_approval_deny(self):
        from task321_readonly_runtime import registered_read_deadline,registered_probe_command
        owner,original,ap,auth,clock=self.fixture(now=3669)
        with registered_read_deadline(owner,ap,Path('/output'),auth,lambda:None,clock=lambda:clock[0]):
            owner.subprocess.run(registered_probe_command(owner,Path('/output'),auth),timeout=1100)
        self.assertEqual(original.run.call_args.kwargs['timeout'],1)
        self.assertEqual(clock[0]+1+30,ap.expires)
        self.assertIs(owner.subprocess,original)
        for field in ('issued','expires'):
            for value in (float('nan'),float('inf'),-float('inf')):
                with self.subTest(field=field,value=value):
                    owner,original,ap,auth,clock=self.fixture()
                    setattr(ap,field,value)
                    with registered_read_deadline(owner,ap,Path('/output'),auth,lambda:None,clock=lambda:clock[0]):
                        with self.assertRaisesRegex(ValueError,'expired/insufficient'):
                            owner.subprocess.run(registered_probe_command(owner,Path('/output'),auth),timeout=1100)
                    original.run.assert_not_called();self.assertIs(owner.subprocess,original)

    def test_actual_main_execute_watchdog_registered_adapter_fake_child_cleanup(self):
        """Actual parser/main/execute/adapter/registered owner; fake IO/child, zero egress.

        These are execution-budget fixtures, NOT measured SQL/cleanup durations or
        native original10 success. The separate same-execute proof uses real PG.
        """
        import signal,subprocess,sys
        from contextlib import contextmanager,ExitStack
        from types import SimpleNamespace
        from unittest.mock import Mock
        from task321_readonly_runtime import registered_probe_command
        c=ExecuteStartup.c;host=c.host;owner=host.g.c.t
        auth=c.load(c.E/'task313/control.json')['auth']
        queries=c.load(c.E/'preregister.json')['queries']
        global_run=subprocess.run;global_port=owner.subprocess
        handlers={s:signal.getsignal(s) for s in (signal.SIGALRM,signal.SIGTERM)}
        for outcome,start in (('slow-ten',100),('success',600),('error',600),
                              ('timeout',600),('cleanup-only',3670),('insufficient',3669.5)):
            with self.subTest(outcome=outcome),tempfile.TemporaryDirectory() as td:
                out=Path(td)/'execute-once';clock=[100];watchdog=[];events=[];launches=[]
                snapshot={str(i):[] for i in range(44)}
                ap=SimpleNamespace(issued=100,expires=3700,current_code_pins=(),
                    old_final_snapshot=c.digest(snapshot),old_operation='TEST-ONLY',
                    old_packet_sha='a'*64,current_packet_sha='b'*64,reviewer='TEST-ONLY')
                raw=(c.LIVE/'trial-paid.jsonl').read_bytes()
                broker=SimpleNamespace(new=dict(ro.BASELINE),ledger=SimpleNamespace(
                    rows=[json.loads(r) for r in raw.splitlines()]),carry=0,
                    current_request=None,stopped=False,
                    encode=Mock(side_effect=AssertionError('no embedding callback')),
                    exchange=Mock(side_effect=AssertionError('no native leaf')))
                @contextmanager
                def fake_pg(*a,**kw):
                    events.append('pg-open')
                    try:yield 'TEST-ONLY-dsn','TEST-ONLY-cid'
                    finally:
                        clock[0]+=30  # Explicit synthetic cleanup reservation, not a measurement.
                        events.append('pg-closed')
                def fake_native(*a,**kw):
                    (out/'trial-paid.jsonl').write_bytes(raw)
                    return broker
                def restored(*a,**kw):
                    clock[0]=start;events.append('restore')
                def alarm(seconds):
                    events.append(('alarm',seconds))
                    if seconds:watchdog.append(clock[0]+seconds)
                    return 0
                def child(cmd,**kw):
                    self.assertIsNot(owner.subprocess,original)
                    self.assertIs(subprocess.run,global_run)
                    self.assertEqual(cmd,registered_probe_command(owner,out,auth))
                    self.assertEqual(kw['timeout'],ap.expires-start-30)
                    self.assertEqual(kw['env']['LH_KNOWLEDGE_DB_URL'],'TEST-ONLY-dsn')
                    self.assertEqual(kw['env']['LH_EMBED_MODEL'],owner.op.EMBED)
                    self.assertEqual(kw['env']['LH_JEV_MODEL'],owner.op.JEV)
                    self.assertEqual(start+kw['timeout']+30,ap.expires)
                    self.assertLessEqual(start+kw['timeout']+30,watchdog[0])
                    launches.append((cmd,kw))
                    if outcome=='timeout':
                        clock[0]+=kw['timeout']
                        raise subprocess.TimeoutExpired(cmd,kw['timeout'])
                    if outcome=='error':raise RuntimeError('TEST-ONLY fake child failure')
                    if outcome=='slow-ten':
                        for q in queries:clock[0]+=120  # 1200s simulated, never slept/called.
                        self.assertGreater(clock[0]-start,1100)
                        self.assertLess(clock[0]-start,kw['timeout'])
                    for q in queries:
                        host.put(out,q['id']+'-public.json',{'TEST_ONLY':True})
                        host.put(out,q['id']+'-registered.json',{'args':{
                            'question':q['query'],'queries':[q['query']],'answer_evidence':True},
                            'result':{'TEST_ONLY':True}})
                    return SimpleNamespace(returncode=0,stdout=b'TEST-ONLY fake child',stderr=b'')
                original=SimpleNamespace(run=Mock(side_effect=child))
                with host.bind_no_egress(),ExitStack() as stack:
                    stack.enter_context(patch.object(sys,'argv',[str(c.__file__),'execute',
                        '--packet',str(Path(td)/'TEST-ONLY-packet'),'--grant-fd','101','--trusted-grant-key-fd','102']))
                    admission=stack.enter_context(patch.object(c,'load_execution',return_value=(ap,out,lambda:None)))
                    for obj,name,value in ((host,'owned_pg',fake_pg),(host,'snapshot',lambda *_:snapshot),
                            (host,'native_broker',fake_native),(host,'independent_restore',restored),
                            (host,'command',lambda *a:b'TEST-ONLY-dump'),(host.g.r,'no_children',lambda *_:0),
                            (host.g.b,'totals',lambda *_:({},'.25')),(owner,'subprocess',original),
                            (time,'time',lambda:clock[0]),(time,'monotonic',lambda:clock[0]),
                            (signal,'alarm',alarm)):
                        stack.enter_context(patch.object(obj,name,value))
                    if outcome in ('slow-ten','success'):c.main()
                    elif outcome=='timeout':
                        with self.assertRaises(subprocess.TimeoutExpired):c.main()
                    elif outcome=='error':
                        with self.assertRaisesRegex(RuntimeError,'fake child failure'):c.main()
                    else:
                        with self.assertRaisesRegex(ValueError,'expired/insufficient'):c.main()
                    admission.assert_called_once_with(Path(td)/'TEST-ONLY-packet',101,102)
                    self.assertIs(owner.subprocess,original)
                self.assertEqual(watchdog,[3700])  # Original outer SIGALRM remains exactly 3600s.
                self.assertEqual(events[0:2],[('alarm',0),('alarm',3600)])
                self.assertEqual(events[-1],('alarm',0))
                self.assertIn('pg-closed',events)
                self.assertLessEqual(clock[0],ap.expires)
                self.assertEqual(len(launches),0 if outcome in ('cleanup-only','insufficient') else 1)
                if not launches:original.run.assert_not_called()
                self.assertIs(owner.subprocess,global_port);self.assertIs(subprocess.run,global_run)
                self.assertEqual({s:signal.getsignal(s) for s in handlers},handlers)
                relay=c.load(out/'relay.json')
                self.assertTrue(relay['server_closed']);self.assertEqual(relay['requests'],[])
                self.assertTrue(c.load(out/'terminal.json')['all_table_rows_equal'])

if __name__=='__main__':unittest.main()
