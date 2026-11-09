"""Standalone deterministic CAS seam, all providers/PG/processes blocked by imported harness."""
import copy,hashlib,json,unittest
from unittest.mock import patch
import test_source_correction_receipt_offline as f
import source_modality as sm
sc,pg=f.source_correction,f.store_pg

class Cursor(f.FakeCursor):
    def execute(self,query,params=None):
        super().execute(query,params)
        if 'select id::text,revision,text,source,active,kind::text' in query:
            keys=('id','revision','text','source','active','kind','host_id','domain','subject_id','alias','form')
            self.description=[(k,) for k in keys];self._next=tuple(self.connection.row.get(k) for k in keys)
        elif query.startswith('select domain from knowledge.fragment'):
            self.description=[('domain',)];self._next=(self.connection.row['domain'],)
class Connection(f.FakeConnection):
    def cursor(self):return Cursor(self)

class SemanticCorrection(unittest.TestCase):
    def setUp(self):
        self.driver=pg.driver
        self.source='# Gate\nPolicy:\nGate must stay closed.\n'
        self.unit={'content':'Gate must stay closed.','source_ranges':[[3,3]],'target_expression':'Gate'}
        self.row={'id':'11111111-1111-1111-1111-111111111111','revision':1,'text':'문은 닫힌다.','active':True,
            'kind':'fact','host_id':'host-a','domain':'보안','subject_id':'22222222-2222-2222-2222-222222222222','alias':'보안-1',
            'source':{'subject':'문','evidence_refs':[{'type':'official_doc','locator':'gate.md:L3','quote':'Gate must stay closed.'}]}}
        import fact_form
        self.row['form'] = fact_form.parse(self.row['text'])
        self.bundle={'fingerprint':'proof','evidence':[{'fingerprint':hashlib.sha256(self.source.encode()).hexdigest(),'origin':'live-root','context':self.source,'quote':'Gate must stay closed.'}]}
    def tearDown(self):pg.driver=self.driver
    def proposal(self):
        text='문은 닫힌 상태를 유지해야 한다.'
        admission=sm.review(lambda role,state,opts:{k:float(k==('supported' if role=='fidelity' else 'obligation')) for k in opts},self.unit,text,'constraint',self.source)
        provider=type('P',(),{'read_fragment':lambda _,fragment:copy.deepcopy(self.bundle)})()
        return sc.review_semantic_correction(self.row,text,'constraint',provider,
            lambda *a,**kw:[{'choice':'supported','probabilities':{'supported':.97}}],
            unit=self.unit,source=self.source,modality_admission=admission)
    def apply(self,row,proposal,**kwargs):
        conn=Connection(row,**kwargs);pg.driver=f.FakeDriver(conn)
        with patch('source_evidence.read_fragment_sources',return_value=self.bundle):
            result=pg.apply_source_correction('offline','host-a',proposal,source_root='.')
        return result,conn
    def test_review_packet_has_full_source_both_kinds_and_no_predecessor_authority(self):
        seen = []
        text = '문은 닫힌 상태를 유지해야 한다.'
        admission = sm.review(lambda role,state,opts:{k:float(k==('supported' if role=='fidelity' else 'obligation')) for k in opts},
                              self.unit,text,'constraint',self.source)
        provider = type('P',(),{'read_fragment':lambda _,fragment:copy.deepcopy(self.bundle)})()
        def judge(state,texts,question,criteria=None):
            seen.append((state,question,criteria))
            return [{'choice':'supported','probabilities':{'supported':.97}}]
        p = sc.review_semantic_correction(self.row,text,'constraint',provider,judge,
                                         unit=self.unit,source=self.source,modality_admission=admission)
        packet = seen[0][0]['fragment']['semantic_correction']
        self.assertEqual(packet['source'],self.source)
        self.assertEqual(packet['current_identity']['kind'],'fact')
        self.assertEqual(packet['proposed_kind'],'constraint')
        self.assertEqual(packet['unit'],self.unit)
        self.assertIn('NOT an entailment authority',seen[0][1])
        self.assertNotIn('DOWNLOAD',seen[0][1])
        self.assertEqual(p['evidence']['semantic_review_context'],packet)
        self.assertTrue(sc.is_verified_correction(p))
    def test_unbound_full_source_rejects_before_review(self):
        self.bundle['evidence'][0]['fingerprint'] = 'different-original'
        with patch.object(sc,'SEMANTIC_QUESTION', 'not-called'):
            p = self.proposal()
        self.assertEqual(p,{'status':'evidence_needed','reason':'semantic_source_not_bound'})
    def test_low_review_probability_still_holds(self):
        text='문은 닫힌 상태를 유지해야 한다.'
        admission=sm.review(lambda role,state,opts:{k:float(k==('supported' if role=='fidelity' else 'obligation')) for k in opts},
                            self.unit,text,'constraint',self.source)
        provider=type('P',(),{'read_fragment':lambda _,fragment:copy.deepcopy(self.bundle)})()
        p=sc.review_semantic_correction(self.row,text,'constraint',provider,
            lambda *a,**kw:[{'choice':'supported','probabilities':{'supported':.89}}],
            unit=self.unit,source=self.source,modality_admission=admission)
        self.assertEqual(p['reason'],'correction_not_semantically_supported')
        self.assertFalse(sc.is_verified_correction(p))
    def test_kind_revision_form_and_auditable_receipt_pending_vector(self):
        p=self.proposal();result,conn=self.apply(self.row,p)
        self.assertEqual(result['revision'],2);self.assertEqual(result['kind'],'constraint')
        self.assertEqual(result['embedding_status'],'pending_current_revision_backfill')
        update=next((q,v) for q,v in conn.statements if q.lstrip().startswith('update knowledge.fragment'))
        self.assertIn('form=%s::jsonb',update[0]);self.assertEqual(update[1][1],'constraint')
        self.assertEqual(json.loads(update[1][2])['then'],['문은 닫힌 상태를 유지해야 한다'])
        leaf=next(v for q,v in conn.statements if 'insert into knowledge.fragment_leaf' in q)
        self.assertEqual(leaf[1],2);self.assertEqual(leaf[5],self.row['subject_id'])
        self.assertEqual(leaf[4],'문은 닫힌 상태를 유지해야 한다')
        receipt=next(v for q,v in conn.statements if 'insert into knowledge.source_correction_receipt' in q)
        e=json.loads(receipt[10]);self.assertEqual(e['semantic_change']['expected_identity']['kind'],'fact')
        self.assertEqual(e['semantic_change']['expected_identity']['source'],self.row['source'])
    def test_stale_revision_source_and_owner_reject_before_write(self):
        p=self.proposal()
        for field,value in [('revision',2),('subject_id','33333333-3333-3333-3333-333333333333'),('domain','다른영역'),('kind','constraint'),('source',{'evidence_refs':[]}),('form',{'kind':'plain','then':['다른 문장']})]:
            row=copy.deepcopy(self.row);row[field]=value
            result,conn=self.apply(row,p)
            self.assertEqual(result,{'status':'stale'},field);self.assertFalse(conn.updated);self.assertFalse(conn.inserted)
    def test_source_changed_under_lock_rejects(self):
        p=self.proposal();self.bundle['fingerprint']='drift'
        result,conn=self.apply(self.row,p);self.assertEqual(result,{'status':'stale'});self.assertFalse(conn.updated)
    def test_serialized_or_tampered_kind_has_no_apply_authority(self):
        p=self.proposal()
        for bad in [dict(p),p]:
            if bad is p:p['evidence']['semantic_change']['corrected_kind']='term'
            with self.assertRaisesRegex(ValueError,'typed-verifier'):self.apply(self.row,bad)
    def test_receipt_failure_rolls_back_and_replay_no_duplicate(self):
        p=self.proposal()
        with self.assertRaisesRegex(RuntimeError,'receipt insert failure'):
            self.apply(self.row,p,fail_on_insert=True)
        result,conn=self.apply(self.row,p,existing_receipt=('receipt',2))
        self.assertEqual(result['status'],'existing');self.assertFalse(conn.updated)

if __name__=='__main__':unittest.main(verbosity=2)
