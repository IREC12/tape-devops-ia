import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import ai_devops as ai
import generar_dashboard as dash

class AssistantTests(unittest.TestCase):
    def test_invalid_repo(self):
        with self.assertRaises(ValueError): ai.gh('../x/y')
    @patch('ai_devops.gh',return_value={'private':True})
    def test_private_repo_rejected(self, mocked):
        with self.assertRaises(ValueError): ai.collect('owner/repo','mantenimiento')
    @patch('ai_devops.gh')
    def test_issues_exclude_pr(self,mocked):
        mocked.side_effect=[{'private':False},[{'number':1,'title':'Bug','body':'omit'},{'number':2,'pull_request':{}}],{'workflow_runs':[]}]
        data=ai.collect('owner/repo','mantenimiento')
        self.assertEqual(data['cantidad_muestra'],1)
        self.assertNotIn('body',data['issues_muestra'][0])
    @patch('ai_devops.gh')
    def test_ci_uses_real_id(self,mocked):
        mocked.side_effect=[{'private':False},{'id':123,'conclusion':'failure','head_sha':'abc'},{'total_count':1,'jobs':[{'name':'test','conclusion':'failure'}]}]
        data=ai.collect('owner/repo','ci','123')
        self.assertEqual(data['run']['conclusion'],'failure')
        self.assertEqual(data['jobs_muestra'][0]['conclusion'],'failure')
        self.assertEqual(mocked.call_args_list[1].args[1],'/actions/runs/123')
    @patch('ai_devops.gh',return_value={'private':False})
    def test_target_injection_rejected(self,mocked):
        with self.assertRaises(ValueError): ai.collect('owner/repo','ci','12;echo')
    def test_missing_key(self):
        with self.assertRaises(ValueError): ai.analyze({},None,'gemini-test')
    def test_bad_model_response(self):
        with self.assertRaises(ValueError): ai.parse_analysis({'candidates':[{'finishReason':'MAX_TOKENS'}]})
    @patch('ai_devops.request_json')
    def test_mocked_gemini(self,mocked):
        data={k:['revisar'] for k in ai.FIELDS}
        mocked.return_value={'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(data)}]}}]}
        result,model=ai.analyze({'status':'failure'},'fake-key','gemini-test')
        self.assertEqual(result,data)
        self.assertNotIn('fake-key',mocked.call_args.args[0])
        self.assertEqual(model,'gemini-test')
    @patch('ai_devops.request_json')
    def test_model_selection(self, mocked):
        mocked.return_value={'models':[
            {'name':'models/gemini-2.5-flash','supportedGenerationMethods':['generateContent']},
            {'name':'models/gemini-3.5-flash','supportedGenerationMethods':['generateContent']},
            {'name':'models/gemini-4.0-flash-preview','supportedGenerationMethods':['generateContent']},
            {'name':'models/gemini-4.0-flash','supportedGenerationMethods':['embedContent']}]}
        self.assertEqual(ai.choose_model('fake-key'),'gemini-3.5-flash')
        self.assertNotIn('fake-key',mocked.call_args.args[0])
    @patch('ai_devops.request_json')
    def test_model_override(self, mocked):
        self.assertEqual(ai.choose_model('fake-key','gemini-test'),'gemini-test')
        mocked.assert_not_called()
    def test_empty_candidates(self):
        with self.assertRaises(ValueError): ai.parse_analysis({'candidates':[]})
    def test_report_files(self):
        with tempfile.TemporaryDirectory() as d:
            ai.write_report(Path(d),{'estado':'ERROR','fecha_utc':'test','error':'HTTP 403'})
            self.assertEqual(json.loads((Path(d)/'informe-devops.json').read_text())['estado'],'ERROR')
    def test_dashboard_metrics(self):
        self.assertEqual(dash.metrics({'runs':[{'conclusion':'success'},{'conclusion':'failure'},{'status':'queued'}]}),{'total':3,'success':1,'failure':1,'other':1})
    def test_offline_dashboard(self):
        with tempfile.TemporaryDirectory() as d:
            dash.build({'estado':'SIN_DATOS','runs':[]},Path(d))
            self.assertTrue((Path(d)/'index.html').is_file())
            self.assertEqual(json.loads((Path(d)/'data/dashboard.json').read_text())['estado'],'SIN_DATOS')
if __name__=='__main__': unittest.main()
