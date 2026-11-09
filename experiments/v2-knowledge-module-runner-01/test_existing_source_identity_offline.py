"""Bounded faux callgraphs only: no model verdicts, DB, HTTP or live controller execution."""
import ast
import copy
import json
import sys
import tempfile
import unittest
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P/'scale-04'))
import existing_source_identity as e
import place_write as pw

ROOT = P.parents[1]
CONTROLLER = ROOT/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/task312.py'
DATA = json.loads((P/'fixtures/task312-new-domain-proposal-DATA.json').read_text())

class ExistingIdentity(unittest.TestCase):
    def setUp(self):
        self.unit = {'host_id':'offline', 'unit_id':'offline-unit', 'target_expression':'code', 'content':'code remains local'}
        self.domain = {'name':'Architecture'}
        self.row = {'name':'code', 'domain':'Architecture', 'description':'code identity', 'aliases':[],
                    'subject_id':'00000000-0000-0000-0000-000000000001',
                    'identity_ref':{'host_id':'offline','domain':'Architecture','subject_id':'00000000-0000-0000-0000-000000000001'}}
        self.source = 'code remains local'
        self.forbidden = Mock(side_effect=AssertionError('unexpected fake port; no external calls'))
        self.ports = pw.Ports(self.forbidden, self.forbidden, self.forbidden, self.forbidden)
        self.legacy = pw.place_identity  # capture BEFORE any patch

    def resolve(self, *, unit=None, domain=None, catalog=None, legacy=None, ports=None):
        return e.resolve(unit or self.unit, domain or self.domain, [self.row] if catalog is None else catalog,
                         ports or self.ports, 5, self.source, legacy_place=legacy or self.legacy)

    def test_ordinary_exact_existing_calls_legacy_once_without_external_ports(self):
        original = copy.deepcopy(self.row)
        legacy = Mock(wraps=self.legacy)
        result = self.resolve(legacy=legacy)
        legacy.assert_called_once_with('subject',self.unit,self.domain,[self.row],self.ports,5,document=self.source)
        self.assertEqual(result['chosen']['subject_id'], self.row['subject_id'])
        self.assertTrue(result['existing_source_identity']['not_admission'])
        self.assertEqual(self.row, original)
        self.forbidden.assert_not_called()

    def test_real_source_owner_and_form_guards_still_run_before_ports(self):
        unit = {**self.unit, 'source_owner':{'version':1,'expression':'code','source_ranges':[[1,1]]}}
        self.resolve(unit=unit)
        with self.assertRaisesRegex(pw.PlacementHeld, 'selected perspective'):
            self.resolve(unit={**unit,'target_expression':'other'})
        with self.assertRaisesRegex(ValueError, 'owner expression absent'):
            self.resolve(unit={**unit,'source_owner':{**unit['source_owner'],'expression':'missing'}})
        row = {**self.row, 'knowledge_form':{'kind':'definition'}}
        with self.assertRaisesRegex(pw.PlacementHeld,'entity/definition identity collision'):
            self.resolve(catalog=[row])
        self.forbidden.assert_not_called()

    def test_postconditions_reject_new_id_domain_host_ref_and_form_drift(self):
        for changes in ({'subject_id':'forced'}, {'domain':'other'}, {'host_id':'other'},
                        {'identity_ref':{**self.row['identity_ref'],'host_id':'other'}},
                        {'knowledge_form':{'kind':'definition'}}):
            with self.subTest(changes=changes):
                callback = Mock(return_value={'chosen':{**self.row,**changes}, 'new':False})
                with self.assertRaises(pw.PlacementHeld): self.resolve(legacy=callback)
                callback.assert_called_once()
        with self.assertRaises(pw.PlacementHeld):
            self.resolve(legacy=lambda *a,**k:{'chosen':self.row,'new':True})
        with self.assertRaisesRegex(pw.PlacementHeld,'cross-domain'):
            self.resolve(domain={'name':'other'})

    def test_missing_capture_fails_without_dynamic_module_lookup(self):
        with patch.object(pw,'place_identity',self.forbidden):
            with self.assertRaises(TypeError):
                e.resolve(self.unit,self.domain,[self.row],self.ports,5,self.source)
        self.forbidden.assert_not_called()

    def test_search_choice_path_uses_only_fake_ports_once(self):
        events = []
        def encode(texts): events.append('encode'); return [[1.,0.] for _ in texts]
        def choose(kind, packet, options): events.append('choose'); return {k:float(k=='c0') for k in options}
        ports = replace(self.ports,encode=encode,choose=choose)
        result = self.resolve(unit={**self.unit,'target_expression':'unmatched'}, ports=ports)
        self.assertEqual(result['chosen']['subject_id'],self.row['subject_id'])
        self.assertEqual(events,['encode','choose'])
        self.forbidden.assert_not_called()

    def test_captured_NEW_business_proposal_is_DATA_not_crossdomain_authority(self):
        review = DATA['review_excerpt']
        self.assertEqual((review['choice'],review['area_kind'],review['valid_scope']),('new','business',True))
        domain = review['proposal']
        self.assertEqual(domain['name'],'활성화')
        # OFFLINE counterfactual, NOT a genuine live verdict: caller's new-domain catalog is empty.
        forced = Mock(return_value={'chosen':self.row,'new':False})
        with self.assertRaisesRegex(pw.PlacementHeld,'same-identity'):
            self.resolve(domain=domain,catalog=[],legacy=forced)
        with self.assertRaisesRegex(pw.PlacementHeld,'cross-domain'):
            self.resolve(domain=domain,catalog=[self.row])
        # Ordinary legacy with no existing subject can only use these fake ports and fail closed.
        events=[]
        def encode(texts): events.append('fake-encode'); return [[1.,0.] for _ in texts]
        def choose(kind, packet, options): events.append('fake-choice'); return {k:float(k=='none') for k in options}
        def ask(*args): events.append('fake-score'); return [0.]
        unit={**self.unit,'source_owner':{'version':1,'expression':'code','source_ranges':[[1,1]]}}
        with self.assertRaisesRegex(pw.PlacementHeld,'selected source-owner DDD held'):
            self.resolve(unit=unit,domain=domain,catalog=[],ports=replace(self.ports,encode=encode,choose=choose,ask=ask))
        self.assertEqual(events,['fake-encode','fake-choice','fake-score'])
        self.forbidden.assert_not_called()

    @unittest.skipUnless(CONTROLLER.is_file(), 'local controller composition evidence not distributed')
    def test_exact_controller_faux_production_restores_hooks_success_error_and_nested(self):
        # Compile only production; no controller imports, configure/run/issue, live SQL or subprocess.
        tree=ast.parse(CONTROLLER.read_text(),filename=str(CONTROLLER))
        node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='production')
        old_place,old_kind=pw.place_identity,pw.fact_kind
        legacy=Mock(wraps=old_place)
        events=[]
        policy=lambda *a,**kw: object()
        broker=NS(complete_role=self.forbidden)
        with tempfile.TemporaryDirectory() as out:
            ns={'__file__':str(CONTROLLER),'Path':Path,'OUT':Path(out),'data':lambda *a:(None,self.unit,self.source),
                'subprocess':NS(run=lambda *a,**kw:NS(returncode=0,stderr='',stdout='')),
                'sys':NS(executable='NOT_EXECUTED'), 'os':NS(environ={}),
                'op':NS(load=lambda *a:{'started':10**12}), 'time':NS(time=lambda:0),
                'put':lambda *a:events.append(a[0]), 'b':NS(HOST='offline',need=lambda v,s:self.assertTrue(v,s)),
                'make_broker':lambda *a:broker,'store':lambda *a:None,
                'c':NS(nr=NS(NormalAdmissionPolicy=policy,ATOMIC_CONTEXT_POLICY='unchanged'),
                       dr=NS(DomainReviewPolicy=policy,TECHNICAL_POLICY='unchanged'),retain_normal_history=lambda *a:None),
                'x':NS(pw=pw,ports_for=lambda *a:self.ports), 'replace':replace,'ExitStack':ExitStack,
                'existing':e,'BASE_PLACE':legacy,'BASE_KIND':old_kind,
                'selected':lambda *a:{'record':{}}, 'd':NS(subjects_for=lambda *a:{})}
            m=NS(catalog=lambda *a:[])
            ns['m']=m
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(CONTROLLER),'exec'),ns)
            def lookup(*args):return pw.place_identity('subject',self.unit,self.domain,[self.row],self.ports,5,document=self.source)
            m.process=lookup
            result=ns['production']('FAKE_NO_DB')
            self.assertEqual(result['chosen']['subject_id'],self.row['subject_id'])
            legacy.assert_called_once()
            self.assertIs(pw.place_identity,old_place);self.assertIs(pw.fact_kind,old_kind)
            # Nested installation must restore the outer hook, not a global original.
            def nested(*args):
                outer=pw.place_identity
                m.process=lookup
                ns['production']('FAKE_NO_DB')
                self.assertIs(pw.place_identity,outer)
                return lookup()
            m.process=nested
            ns['production']('FAKE_NO_DB')
            self.assertEqual(legacy.call_count,3)
            def error(*args):raise RuntimeError('faux process failure')
            m.process=error
            with self.assertRaisesRegex(RuntimeError,'faux process failure'):ns['production']('FAKE_NO_DB')
            self.assertIs(pw.place_identity,old_place);self.assertIs(pw.fact_kind,old_kind)
        self.forbidden.assert_not_called()

if __name__=='__main__':unittest.main()
