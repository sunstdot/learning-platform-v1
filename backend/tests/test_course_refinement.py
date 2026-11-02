import json
from pathlib import Path
import tempfile
import unittest

from services import course_refinement as service


class RefinementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name)
        for part in ('curriculum', 'books', 'cache'):
            (self.data / part).mkdir()
        self.original = {'book_id':service.BOOK_ID, 'goal':'从零构建一个大语言模型','title':'原课程',
                         'steps':[{'step_id':'step_1','title':'原课名','estimated_minutes':60}],
                         'lessons':{'step_1':{'action_steps':[{'order':1,'action':'原小节','detail':'原代码'}],
                                               'learning_radar':{'experts':[{'name':'原人物'}],'resources':[{'title':'原阅读'}]}}}}
        self.overlay = {'step_1':{'previous':'沿用原课程','source_refs':[{'chunk_id':'chunk_003'}],
                                   'actions':[{'order':1,'action':'原小节','concise':'只讲新增机制','expected':'原结果','source_refs':[{'chunk_id':'chunk_003'}]}]}}
        self.write('curriculum/llm-course-original.json',self.original)
        self.write('curriculum/llm-course-refinements.json',self.overlay)
        self.write('books/'+service.BOOK_ID+'.json',{'chunks':[{'id':'chunk_003','heading':'1.1 原文','content':'原书证据'}]})
        self.old_ai={'mode':'autopilot','autopilotIdx':0,'autopilot':{'0':'原详细解释'},'exercise':{'answer':'我原先的回答'}}
        self.write('cache/plans.json',{'plans':{service.PLAN_KEY:{'bookId':service.BOOK_ID,'goal':self.original['goal'],'currentStepId':'step_1','createdAt':12},service.RETIRED_KEY:{'curriculumVersion':2}},'activePlanKey':service.RETIRED_KEY})
        self.write(service.cache_directory(self.data).relative_to(self.data)/'step_1.json', {'stepDetail':self.original['lessons']['step_1'],'aiCache':self.old_ai})

    def write(self,name,value):
        p=self.data/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False))

    def test_restores_original_structure_right_panel_and_original_state(self):
        result=service.install_refinements(self.data)
        self.assertTrue(Path(result['backup']).exists())
        idx=json.loads((self.data/'cache/plans.json').read_text())
        plan=idx['plans'][service.PLAN_KEY]
        self.assertEqual(idx['activePlanKey'],service.PLAN_KEY)
        self.assertNotIn(service.RETIRED_KEY,idx['plans'])
        self.assertEqual(plan['steps'][0]['title'],'原课名')
        self.assertEqual(plan['steps'][0]['estimated_minutes'],60)
        lesson=json.loads((service.cache_directory(self.data)/'step_1.json').read_text())
        self.assertEqual(lesson['stepDetail']['learning_radar'],self.original['lessons']['step_1']['learning_radar'])
        self.assertEqual(lesson['stepDetail']['action_steps'],self.original['lessons']['step_1']['action_steps'])
        self.assertEqual(lesson['aiCache'],self.old_ai)
        self.assertEqual(lesson['stepDetail']['refinement']['actions'][0]['concise'],'只讲新增机制')

    def test_cannot_change_section_identity_or_count(self):
        self.overlay['step_1']['actions'][0]['action']='重新划分'
        with self.assertRaisesRegex(ValueError,'小节'):
            service.validate_refinements(self.original,self.overlay,{'chunk_003'})

    def test_targeted_correction_changes_body_only(self):
        self.overlay['step_1']['actions'][0]['detail_override']='修正后的代码'
        self.write('curriculum/llm-course-refinements.json',self.overlay)
        detail=service.refined_lesson('step_1',self.data)
        self.assertEqual(detail['action_steps'][0],{'order':1,'action':'原小节','detail':'修正后的代码'})

    def test_refresh_and_repeated_start_preserve_notes_and_radar(self):
        service.install_refinements(self.data)
        p=service.cache_directory(self.data)/'step_1.json';e=json.loads(p.read_text())
        e['aiCache']['learning']={'actionIndex':0,'notes':{'0':'我的记录'},'updatedAt':'2026-10-08T12:00:00Z'}
        p.write_text(json.dumps(e))
        self.assertFalse(service.install_refinements(self.data)['migrated'])
        service.install_refinements(self.data,refresh=True)
        self.assertEqual(json.loads(p.read_text())['aiCache']['learning'],e['aiCache']['learning'])

    def test_tutor_uses_exact_original_action_and_its_notes(self):
        text=service.refined_tutor_context(service.BOOK_ID,'step_1',0,{'notes':{'0':'我不明白参数变化'}},self.data)
        self.assertIn('原小节',text)
        self.assertIn('原书证据',text)
        self.assertIn('我不明白参数变化',text)
        with self.assertRaisesRegex(ValueError,'小节'):
            service.refined_tutor_context(service.BOOK_ID,'step_1',1,{},self.data)

    def test_tutor_can_explain_the_current_check_and_selected_option(self):
        self.overlay['step_1']['actions'][0]['check']={'question':'何时更新参数？','options':['backward','step'],'answer':1,'explanation':'step才更新'}
        self.write('curriculum/llm-course-refinements.json',self.overlay)
        text=service.refined_tutor_context(service.BOOK_ID,'step_1',0,{'answers':{'0':0}},self.data)
        self.assertIn('何时更新参数',text)
        self.assertIn('step才更新',text)
        self.assertIn('backward',text)

    def test_reloading_detail_keeps_custom_sidebar(self):
        entry={'stepDetail':{'learning_radar':{'experts':[{'name':'更新后的人物'}]}},'aiCache':self.old_ai}
        self.write(service.cache_directory(self.data).relative_to(self.data)/'step_1.json',entry)
        self.assertEqual(service.refined_lesson('step_1',self.data)['learning_radar'],entry['stepDetail']['learning_radar'])

    def test_step_v4_survives_v3_rebuild_and_refresh(self):
        sections=[{'order':1,'action':'原小节','body':'生成内容','new_concepts':[],'recall':[],'visual':None,
                   'todo':{'form':'diagram','reason':'r','suggestion':'s'},'quote':None,'observable':'o',
                   'verify':{'question':'q','options':['a'],'answer':0,'explanation':'e'}}]
        path=service.cache_directory(self.data)/'step_1.json'
        entry=json.loads(path.read_text())
        entry['stepDetail']['step_v4']={'content_version':4,'sections':sections}
        path.write_text(json.dumps(entry,ensure_ascii=False))
        self.assertEqual(service.refined_lesson('step_1',self.data)['step_v4'],entry['stepDetail']['step_v4'])
        service.install_refinements(self.data,refresh=True)
        installed=json.loads(path.read_text())
        self.assertEqual(installed['stepDetail']['step_v4'],{'content_version':4,'sections':sections})
        self.assertEqual(installed['stepDetail']['learning_radar'],self.original['lessons']['step_1']['learning_radar'])
        self.assertEqual(installed['aiCache'],self.old_ai)

    def test_inline_legacy_cache_is_migrated_with_notes_and_sidebar(self):
        p=service.cache_directory(self.data)/'step_1.json';p.unlink()
        idx=json.loads((self.data/'cache/plans.json').read_text())
        old=idx['plans'][service.PLAN_KEY]
        old['aiCache']={'step_1':self.old_ai}
        old['stepDetailCache']={'step_1':{'learning_radar':{'experts':[{'name':'内联人物'}]}}}
        self.write('cache/plans.json',idx)
        service.install_refinements(self.data)
        installed=json.loads(p.read_text())
        self.assertEqual(installed['aiCache'],self.old_ai)
        self.assertEqual(installed['stepDetail']['learning_radar'],old['stepDetailCache']['step_1']['learning_radar'])

    def test_visual_course_replaces_generated_wall_of_text_but_preserves_learner_work(self):
        self.overlay['step_1']['presentation']='visual-first'
        self.overlay['step_1']['actions'][0]['illustration']={'title':'参数更新', 'nodes':[{'label':'w','detail':'1'},{'label':'step','detail':'1.4'}], 'edges':[{'from':0,'to':1,'label':'更新'}], 'takeaway':'参数改变'}
        self.write('curriculum/llm-course-refinements.json',self.overlay)
        result=service.install_refinements(self.data)
        entry=json.loads((service.cache_directory(self.data)/'step_1.json').read_text())
        self.assertNotIn('原详细解释',entry['aiCache']['autopilot']['0'])
        self.assertIn('只讲新增机制',entry['aiCache']['autopilot']['0'])
        self.assertEqual(entry['aiCache']['exercise'],self.old_ai['exercise'])
        self.assertEqual(entry['aiCache']['autopilotIdx'],self.old_ai['autopilotIdx'])
        import zipfile
        with zipfile.ZipFile(result['backup']) as archive:
            old=json.loads(archive.read(str((service.cache_directory(self.data)/'step_1.json').relative_to(self.data))))
        self.assertEqual(old['aiCache']['autopilot'],self.old_ai['autopilot'])


if __name__=='__main__':unittest.main()
