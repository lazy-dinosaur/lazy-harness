"""Changed-authority offline seam checks only. Fixtures are not live verdicts."""
import ast,copy,json,os,sqlite3,sys,tempfile,time,unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import bounded_recovery as r
import identity_evidence as e
import domain_source_review as d
import source_role_contract as c
from writer_worker import digest
from source_anchor_proof import source_sha

class Recovery(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);os.chmod(self.root,0o700);(self.root/'.local').mkdir(mode=0o700);self.private=self.root/'.local/private';self.private.mkdir(mode=0o700)
  self.specs=[r.RecoverySpec(k,'h','parent-'+k,'sha','input',role,2 if k=='A' else 1,'explicit user exception/source repair','evidence') for k,role in r._ROLES.items()]
  self.conflict=False;self.auth=r.HostRecoveryAuthority(self.specs,lambda s:not self.conflict)
  self.j=r.RecoveryJournal.provision(self.private,self.auth,time.time()+100)
 def tearDown(self):self.tmp.cleanup()
 def reserve(self,s,**kw):
  args=dict(case=s.case,host=s.host,parent=s.parent,source_sha=s.source_sha,input_sha=s.input_sha,role=s.role,used=s.used);args.update(kw);return self.j.reserve(self.auth,s,**args)
 def test_A_writer2_to3_once_persisted_no_refund(self):
  s=self.specs[0];self.assertEqual(self.reserve(s)['attempt'],3);self.j.finish('A','UNKNOWN')
  self.j=r.RecoveryJournal(self.private)
  with self.assertRaisesRegex(ValueError,'one-use'):self.reserve(s)
  self.assertEqual(self.j.snapshot()[0]['state'],'UNKNOWN')
 def test_wrong_role_case_parent_source_count_input_reject_before_reservation(self):
  s=self.specs[0]
  for key,value in [('role',c.__name__),('case','D'),('host','other'),('parent','other'),('source_sha','other'),('input_sha','other'),('used',0)]:
   with self.subTest(key=key),self.assertRaises(ValueError):self.reserve(s,**{key:value})
  self.assertEqual(self.j.snapshot(),[])
 def test_untrusted_flags_and_serialized_grant_never_authority(self):
  s=self.specs[0]
  with self.assertRaises(ValueError):self.j.reserve({},vars(s),case='A',host='h',parent=s.parent,source_sha='sha',input_sha='input',role='write',used=2)
  with self.assertRaises(ValueError):r.HostRecoveryAuthority([vars(s)],lambda _:True)
 def test_C_owner_D_normal_separate_no_D_writer_or_A_fourth(self):
  for s in self.specs[1:]:
   with self.assertRaises(ValueError):self.reserve(s,role='write')
   self.reserve(s);self.j.finish(s.case,'DONE')
  with self.assertRaises(ValueError):replace(self.specs[0],used=3).check()
  self.assertEqual(len(self.j.snapshot()),2)
 def test_expired_and_genuine_old_negative_conflict_terminal(self):
  self.conflict=True
  with self.assertRaisesRegex(ValueError,'conflicting'):self.reserve(self.specs[0])
  self.conflict=False
  with sqlite3.connect(self.j.path) as db:db.execute('update grants set expires=?',(time.time()-1,))
  with self.assertRaisesRegex(ValueError,'expired'):self.reserve(self.specs[0])
  self.assertEqual(self.j.snapshot(),[])

class IdentityEvidence(unittest.TestCase):
 def setUp(self):
  self.source='keep code local\ncode MUST NOT be production credential';self.unit={'host_id':'h','unit_id':'u','content':'code MUST NOT be production credential','target_expression':'code','source_ranges':[[2,2]]}
  self.row={'subject_id':'sid','domain':'scope','name':'code','identity_ref':{'host_id':'h','domain':'scope','subject_id':'sid'}}
  self.ref={'type':'official_doc','quote':'keep code local','locator':'source.md#L1-L1@sha256:'+source_sha(self.source)}
  self.fragment={'id':'fid','host_id':'h','domain':'scope','subject_id':'sid','revision':1,'active':True,'text':'code stays local','kind':'constraint','source':{'evidence_refs':[self.ref]}}
 def bundle(self):return e.bundle(self.unit,self.source,'source.md',{'scope':[self.row]},[self.fragment],['fid'])
 def test_current_same_domain_ref_and_SOURCE_proof_not_forced_selection(self):
  v=self.bundle();self.assertEqual(v['candidates'][0]['subject'],self.row);self.assertTrue(v['candidates'][0]['same_document_is_not_same_object']);self.assertTrue(v['candidates'][0]['not_admission'])
  self.assertNotIn('chosen',v)
 def test_foreign_ref_domain_stale_SOURCE_rejected(self):
  for field in ('domain','host_id','subject_id'):
   original=copy.deepcopy(self.row);self.row['identity_ref'][field]='other'
   with self.assertRaises(ValueError):self.bundle()
   self.row=original
  self.ref['quote']='wrong'
  with self.assertRaises(ValueError):self.bundle()
 def test_bundle_actually_serialized_and_semantically_bound(self):
  calls=[]
  def callback(req):calls.append(req);raise ValueError('fixture ends before provider')
  policy=d.DomainReviewPolicy('h','fixture','fixture',callback,d.TECHNICAL_POLICY,identity_evidence=lambda *a:self.bundle())
  req=d.build_request(self.unit,self.source,[{'name':'scope'}],{},policy)
  actual=json.loads(req['context']['messages'][0]['content'])['data']['existing_identity_evidence'];self.assertEqual(actual,self.bundle())
  with self.assertRaises(ValueError):d.review(self.unit,self.source,[{'name':'scope'}],{},policy)
  entry=next(iter(policy._reviews._entries.values()));self.assertEqual(entry['request'],req)
  # A transport-only change cannot refresh a negative. Material bundle delta is distinct input.
  with self.assertRaisesRegex(ValueError,'prior semantic'):d.review(self.unit,self.source,[{'name':'scope'}],{},policy)
  self.assertEqual(len(calls),1)
 def test_actual_controller_faux_closure_success_error_nested_no_hook_leak(self):
  from types import SimpleNamespace as NS
  from contextlib import ExitStack
  from unittest.mock import Mock
  import place_write as pw
  import existing_source_identity as existing
  path=Path(__file__).resolve().parents[2]/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/task313.py'
  tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='production')
  old_place,old_kind=pw.place_identity,pw.fact_kind;legacy=Mock(wraps=old_place)
  forbidden=Mock(side_effect=AssertionError('unexpected live/fake port'))
  ports=pw.Ports(forbidden,forbidden,forbidden,forbidden)
  unit={'host_id':'h','unit_id':'u','content':'code local','target_expression':'code'}
  row={'subject_id':'00000000-0000-0000-0000-000000000001','name':'code','domain':'scope','description':'local code','aliases':[], 'identity_ref':{'host_id':'h','domain':'scope','subject_id':'00000000-0000-0000-0000-000000000001'}}
  case={'case':'B','record':'R01','unit':unit,'eligibility':{'eligible':True}}
  policy=lambda *a,**kw:object();broker=NS(complete_role=forbidden)
  with tempfile.TemporaryDirectory() as out:
   ns={'__file__':str(path),'OUT':Path(out),'Path':Path,'ACTIVE_CASE':None,'source_for':lambda *a:'code local','need':lambda v,s:self.assertTrue(v,s),
       'op':NS(load=lambda p:{'deadline':10**12} if p.name=='control.json' else {}),'time':NS(time=lambda:0),
       'run_issuer':lambda *a:NS(returncode=0,stdout='',stderr=''),'sys':NS(executable='NOT_EXECUTED'),'os':NS(environ={}),
       'put':lambda *a:None,'make_broker':lambda *a:broker,'store':lambda *a:None,'retain_negatives':lambda *a:None,
       'c':NS(nr=NS(NormalAdmissionPolicy=policy,ATOMIC_CONTEXT_POLICY='unchanged'),dr=NS(DomainReviewPolicy=policy,TECHNICAL_POLICY='unchanged')),
       'b':NS(HOST='h'),'evidence_provider':lambda *a:None,'x':NS(pw=pw,ports_for=lambda *a:ports),
       'replace':replace,'ExitStack':ExitStack,'g':NS(existing=existing),'BASE_PLACE':legacy,'BASE_KIND':old_kind,
       'selected':lambda *a:{'record':{}},'d':NS(subjects_for=lambda *a:{})}
   m=NS(catalog=lambda *a:[]);ns['m']=m
   exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
   def lookup(*args):return pw.place_identity('subject',unit,{'name':'scope'},[row],ports,5,document='code local')
   m.process=lookup
   result=ns['production']('FAUX_NO_DB',case);self.assertEqual(result['chosen']['subject_id'],row['subject_id']);legacy.assert_called_once()
   self.assertIs(pw.place_identity,old_place);self.assertIs(pw.fact_kind,old_kind)
   def nested(*args):
    outer=pw.place_identity;m.process=lookup;ns['production']('FAUX_NO_DB',case);self.assertIs(pw.place_identity,outer);return lookup()
   m.process=nested;ns['production']('FAUX_NO_DB',case);self.assertEqual(legacy.call_count,3)
   def error(*args):raise RuntimeError('faux failure')
   m.process=error
   with self.assertRaisesRegex(RuntimeError,'faux failure'):ns['production']('FAUX_NO_DB',case)
   self.assertIs(pw.place_identity,old_place);self.assertIs(pw.fact_kind,old_kind)
  forbidden.assert_not_called()

class AuditBlockers(unittest.TestCase):
 def nodes(self,names):
  path=Path(__file__).resolve().parents[2]/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/task313.py'
  tree=ast.parse(path.read_text());return path,[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
 def test_frozen_bundle_equality_blocks_authority_drift(self):
  from types import SimpleNamespace as NS
  path,nodes=self.nodes({'current_case'})
  with tempfile.TemporaryDirectory() as tmp:
   out=Path(tmp);cases=[{'case':'A','role':'write'}];plan=copy.deepcopy(cases)
   def need(v,s):
    if not v:raise ValueError(s)
   ns={'OUT':out,'op':NS(load=lambda p:cases if p.name=='frozen-cases.json' else {'cases':plan}),'need':need}
   exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),ns)
   self.assertEqual(ns['current_case']('A'),cases[0]);cases[0]['role']='unapproved'
   with self.assertRaisesRegex(ValueError,'selection'):ns['current_case']('A')
 def test_deadline_unwinds_and_issuer_group_stopped_joined(self):
  from types import SimpleNamespace as NS
  import subprocess,signal
  path,nodes=self.nodes({'DeadlineExpired','deadline_signal','arm','run_issuer'})
  events=[];receipts=[]
  class Fake:
   pid=123456;returncode=None
   def __init__(self):self.calls=0
   def communicate(self,timeout):
    self.calls+=1
    if self.calls==1:raise subprocess.TimeoutExpired('FAUX',timeout)
    self.returncode=-15;events.append('joined');return ('','')
   def poll(self):return self.returncode
   def wait(self,timeout):self.returncode=-9;events.append('waited');return -9
  fake=Fake()
  ns={'__file__':str(path),'Path':Path,'OUT':Path('/FAUX'),'sys':NS(executable='NOT_EXECUTED'),
      'os':NS(environ={},killpg=lambda pid,sig:events.append(('kill-owned-group',pid,sig))),
      'signal':NS(SIGTERM=signal.SIGTERM,SIGALRM=signal.SIGALRM,SIGKILL=signal.SIGKILL,signal=lambda *a:events.append('handler'),alarm=lambda n:events.append(('alarm',n))),
      'subprocess':NS(Popen=lambda *a,**kw:fake,PIPE=subprocess.PIPE,TimeoutExpired=subprocess.TimeoutExpired,CompletedProcess=subprocess.CompletedProcess),
      'put':lambda name,v:receipts.append(v),'r':NS(no_children=lambda _:1)}
  exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),ns)
  with self.assertRaises(ns['DeadlineExpired']):ns['deadline_signal']()
  ns['arm'](12);self.assertEqual(events.count('handler'),2)
  with self.assertRaises(subprocess.TimeoutExpired):ns['run_issuer']('A','FAUX',1)
  self.assertIn(('kill-owned-group',fake.pid,signal.SIGTERM),events);self.assertIn('joined',events)
  self.assertTrue(receipts[0]['terminal']);self.assertEqual(receipts[0]['state'],'UNKNOWN');self.assertTrue(receipts[0]['cleanup_only_no_authority_extension'])

if __name__=='__main__':unittest.main()
