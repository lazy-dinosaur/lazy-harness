"""Trusted startup/CLI boundary, no sockets, DB, models or subprocess effects."""
import io,json,unittest
from unittest.mock import patch
import answer_review_ipc as ipc
import answer_review_adapter as ar
import knowledge_cli as cli

class StartupIPC(unittest.TestCase):
    def test_private_pipe_roundtrip_unavailable_is_not_legacy(self):
        output=io.StringIO();reply=io.StringIO('{"ok":false}\n')
        with patch.object(ipc.os,'dup',side_effect=lambda n:n),patch.object(ipc.os,'fdopen',side_effect=[output,reply]):
            policy=ipc.stdio_policy('host','sdk','reader')
        ar.bound(policy,'host')
        self.assertEqual(policy.model,'reader')
        # The adapter's unavailable result is rejected, not replaced by Jev.
        from test_answer_evidence_review_offline import proof
        from test_answer_evidence_offline import row
        import answer_evidence_review as rv
        result=rv.review_disagreement('q',[row()],{'x':'support'},'insufficient',None,'old',prove=proof,policy=policy)
        self.assertEqual(result['reason_code'],'review_error');self.assertEqual(result['source_ids'],[])
        request=json.loads(output.getvalue())
        self.assertEqual(request['role'],'answer-review');self.assertNotIn('db_url',output.getvalue())
        self.assertEqual(json.loads(request['context']['messages'][0]['content'])['data']['state']['review']['question'],'q')
    def test_selector_without_inherited_host_port_fails(self):
        with patch.object(ipc.os,'dup',side_effect=OSError('no host port')):
            with self.assertRaises(OSError):ipc.stdio_policy('h','p','m')
    def test_query_cannot_construct_authority_or_callback(self):
        cfg={'default_host':'host','jev_model':'old'}
        with patch.object(cli.config,'require',return_value=cfg),patch.object(cli.config,'load',return_value=cfg),patch('worker_tools.make_ask'):
            for field in ['answer_review_policy','provider','model','complete','command','source_root','--answer-review-stdio']:
                with self.assertRaisesRegex(ValueError,'invalid knowledge_search argument'):
                    cli.tools('unused','search',{'question':'q','queries':['q'],field:'forged'})
    def test_default_none_and_constructor_selected_policy_forwarded(self):
        cfg={'default_host':'host','jev_model':'old'};policy=ar.ReviewPolicy('host','sdk','reader',None)
        with patch.object(cli.config,'require',return_value=cfg),patch.object(cli.config,'load',return_value=cfg),patch('worker_tools.make_ask'),patch('worker_tools.search',return_value={}) as search:
            cli.tools('unused','search',{'question':'q','queries':['q']})
            self.assertIsNone(search.call_args.kwargs['answer_review_policy'])
            cli.tools('unused','search',{'question':'q','queries':['q']},answer_review_policy=policy)
            self.assertIs(search.call_args.kwargs['answer_review_policy'],policy)
            with self.assertRaises(ValueError):cli.tools('unused','search',{'question':'q','queries':['q'],'host_id':'foreign'},answer_review_policy=policy)

if __name__=='__main__':unittest.main()
