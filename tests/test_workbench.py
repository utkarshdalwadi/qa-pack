import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'skills/qa-session-lead/scripts'))
import qa


def profile(root):
    return {'schema_version':1,'project':'Test','root':str(root),'build':'RC1','environment':'isolated',
            'rollback':{'verified':True,'owner':'tester','trigger':'contract fails','mechanism':'discard synthetic state'},
            'checks':[{'id':'API-A','title':'Example API contract','scope':'api','critical':True,'method':'command',
                       'oracle':{'type':'exit_code','pass_code':0,'product_fail_codes':[1]},'argv':[sys.executable,'-c','pass'],
                       'timeout_seconds':2,'severity_on_fail':'S1','layer':'backend','tags':['smoke','release']}]}


class WorkbenchTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.p=profile(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, program):
        self.p['checks'][0]['argv']=[sys.executable,'-c',program]
        plan=qa.make_plan(self.p,'smoke',3)
        return qa.execute(plan,self.root/'run')

    def test_command_success_is_scoped_and_has_evidence(self):
        record=self.run_check('print("api_token=do-not-store")')
        self.assertEqual('pass',record['results'][0]['outcome'])
        self.assertEqual('api',record['results'][0]['scope'])
        self.assertEqual('GO',qa.recommendation(record,'RC1')[0])
        self.assertNotIn('do-not-store', ''.join(p.read_text() for p in (self.root/'run').rglob('*') if p.is_file()))
        self.assertNotIn('argv',json.loads((self.root/'run/plan.json').read_text())['checks'][0])

    def test_known_assertion_failure_and_unknown_exit_differ(self):
        result=self.run_check('raise SystemExit(1)')
        self.assertEqual('fail',result['results'][0]['outcome'])
        self.assertEqual('HOLD',qa.recommendation(result,'RC1')[0])

    def test_unexpected_exit_is_inconclusive(self):
        record=self.run_check('raise SystemExit(7)')
        self.assertEqual('inconclusive',record['results'][0]['outcome'])
        self.assertEqual('HOLD',qa.recommendation(record,'RC1')[0])

    def test_timeout_is_blocked(self):
        self.p['checks'][0]['timeout_seconds']=0.05
        record=self.run_check('import time;time.sleep(2)')
        self.assertEqual('blocked',record['results'][0]['outcome'])
        self.assertEqual('timed_out',record['results'][0]['reason'])

    def test_missing_command_is_blocked(self):
        self.p['checks'][0]['argv']=['qa-pack-nonexistent-tool']
        record=qa.execute(qa.make_plan(self.p,'smoke',3),self.root/'run')
        self.assertEqual('blocked',record['results'][0]['outcome'])

    def test_skipped_critical_is_visible_and_prevents_go(self):
        self.p['checks'][0]['tags']=['retest']
        record=qa.execute(qa.make_plan(self.p,'smoke',3),self.root/'run')
        self.assertEqual(['API-A'],record['coverage']['not_reached'])
        self.assertEqual('GAP ASSESSMENT',qa.recommendation(record,'RC1')[0])

    def test_browser_check_is_not_claimed_executed(self):
        self.p['checks'][0].update(method='browser',oracle='User reaches authenticated home')
        record=qa.execute(qa.make_plan(self.p,'smoke',3),self.root/'run')
        self.assertEqual('blocked',record['results'][0]['outcome'])
        self.assertEqual([],record['coverage']['tested'])

    def test_assemble_preserves_provenance_and_missing_checks(self):
        self.p['checks'].append({**self.p['checks'][0],'id':'API-B'})
        plan=qa.make_plan(self.p,'smoke',3)
        record=qa.assemble(plan,[{'id':'API-A','outcome':'pass','provenance':'reported','evidence':[{'kind':'log','ref':'human-note.md','redacted':True}]}])
        self.assertEqual('reported',record['results'][0]['provenance'])
        self.assertEqual(['API-B'],record['coverage']['not_reached'])
        self.assertEqual('HOLD',qa.recommendation(record,'RC1')[0])

    def test_assemble_rejects_fabrication_and_scope_mismatch(self):
        plan=qa.make_plan(self.p,'smoke',3)
        for observation in [{'id':'UNKNOWN','outcome':'pass','provenance':'observed'},
                            {'id':'API-A','outcome':'pass','provenance':'inferred'},
                            {'id':'API-A','outcome':'pass','provenance':'observed'},
                            {'id':'API-A','outcome':'blocked','subtype':'env','provenance':'observed','scope':'browser'}]:
            with self.subTest(observation=observation), self.assertRaises(ValueError):
                qa.assemble(plan,[observation])

    def test_wrong_build_and_missing_rollback_block_unqualified_go(self):
        record=self.run_check('pass')
        self.assertEqual('HOLD',qa.recommendation(record,'RC2')[0])
        record['rollback']={'verified':False}
        self.assertEqual('CONDITIONAL GO',qa.recommendation(record,'RC1')[0])

    def test_no_critical_inventory_or_no_oracle_cannot_go(self):
        record=self.run_check('pass')
        record['inventory'][0]['critical']=False
        record['results'][0]['critical']=False
        self.assertEqual('GAP ASSESSMENT',qa.recommendation(record,'RC1')[0])
        record['inventory'][0]['critical']=True
        record['results'][0]['critical']=True
        record['results'][0].pop('oracle')
        self.assertEqual('HOLD',qa.recommendation(record,'RC1')[0])

    def test_invalid_plan_and_escape_are_rejected(self):
        for mutation in [lambda p:p['checks'].append(dict(p['checks'][0])),
                         lambda p:p['checks'][0].update(cwd='..'),
                         lambda p:p['checks'][0].update(critical='true'),
                         lambda p:p['checks'][0].update(timeout_seconds=-1),
                         lambda p:p['checks'][0]['oracle'].update(product_fail_codes=[0])]:
            p=copy.deepcopy(self.p);mutation(p)
            with self.assertRaises(ValueError):
                qa.make_plan(p,'smoke',3)

    def test_discovery_skips_dependencies_and_symlinks(self):
        (self.root/'package.json').write_text('{}')
        (self.root/'node_modules').mkdir();(self.root/'node_modules/package.json').write_text('{}')
        (self.root/'alias').symlink_to(self.root/'node_modules',target_is_directory=True)
        record=qa.inventory(self.root)
        self.assertEqual(['package.json'],record['manifests'])

    def test_records_and_outputs_cannot_be_overwritten(self):
        plan=qa.make_plan(self.p,'smoke',3)
        qa.execute(plan,self.root/'run')
        with self.assertRaises(FileExistsError):
            qa.execute(plan,self.root/'run')

    def test_actual_http_fixture_catches_injected_defect_and_retest(self):
        base=json.loads((ROOT/'examples/solo-api/profile.json').read_text())
        fault=json.loads((ROOT/'examples/solo-api/profile.fault.json').read_text())
        for p in (base,fault):
            p['root']=str(ROOT)
            for check in p['checks']:
                check['argv'][0]=sys.executable
        old=qa.execute(qa.make_plan(fault,'release',30),self.root/'old')
        new=qa.execute(qa.make_plan(base,'release',30),self.root/'new')
        self.assertEqual(['API-IDEMPOTENCY'],[r['id'] for r in old['results'] if r['outcome']=='fail'])
        self.assertEqual('HOLD',qa.recommendation(old,fault['build'])[0])
        self.assertEqual(['pass']*4,[r['outcome'] for r in new['results']])
        self.assertEqual('GO',qa.recommendation(new,base['build'])[0])

    def test_unit_only_and_running_checkpoint_cannot_get_go(self):
        record=self.run_check('pass')
        record['inventory'][0]['scope']='unit'
        record['results'][0]['scope']='unit'
        self.assertEqual('GAP ASSESSMENT',qa.recommendation(record,'RC1')[0])
        checkpoint=qa.load_record(self.root/'run/checkpoints/0001.json')
        self.assertEqual('HOLD',qa.recommendation(checkpoint,'RC1')[0])

    def test_assembler_rejects_duplicate_execution_results(self):
        plan=qa.make_plan(self.p,'smoke',3)
        item={'id':'API-A','outcome':'inconclusive','provenance':'observed'}
        with self.assertRaisesRegex(ValueError,'duplicate id'):
            qa.assemble(plan,[item,item])

    def test_deadline_leaves_remaining_critical_checks_unreached(self):
        self.p['checks'][0]['argv']=[sys.executable,'-c','import time;time.sleep(1)']
        self.p['checks'].append({**self.p['checks'][0],'id':'API-B'})
        record=qa.execute(qa.make_plan(self.p,'smoke',0.05),self.root/'run')
        self.assertEqual('blocked',record['results'][0]['outcome'])
        self.assertEqual(['API-B'],record['coverage']['not_reached'])
        self.assertEqual('HOLD',qa.recommendation(record,'RC1')[0])

    def test_imported_contradictory_scope_and_coverage_are_rejected(self):
        record=self.run_check('pass')
        for mutate in [lambda d:d['results'][0].update(scope='unit'),
                       lambda d:d['coverage'].update(tested=[],blocked=['API-A'],not_reached=['API-A']),
                       lambda d:d['coverage'].update(blocked='API-A')]:
            bad=copy.deepcopy(record);mutate(bad)
            with self.subTest(record=bad), self.assertRaises(ValueError):
                qa.recommendation(bad,'RC1')

    def test_incomplete_linked_execution_is_rejected(self):
        record=self.run_check('pass')
        record['results'][0]['execution_id']='remote-1'
        record['executions']=[{'id':'remote-1','status':'running'}]
        with self.assertRaisesRegex(ValueError,'incomplete execution'):
            qa.recommendation(record,'RC1')
        record['executions'][0]['status']='completed'
        record['execution_state']='failed'
        self.assertEqual('HOLD',qa.recommendation(record,'RC1')[0])

    def test_missing_plan_fields_do_not_execute_or_create_output(self):
        plan=qa.make_plan(self.p,'smoke',3)
        marker=self.root/'executed'
        plan['checks'][0]['argv']=[sys.executable,'-c',f'from pathlib import Path;Path({str(marker)!r}).touch()']
        for field in ['preset','rollback','root']:
            invalid=copy.deepcopy(plan);invalid.pop(field)
            with self.subTest(field=field), self.assertRaises(ValueError):
                qa.execute(invalid,self.root/'invalid-run')
            self.assertFalse(marker.exists())
            self.assertFalse((self.root/'invalid-run').exists())

    def test_report_checks_local_artifact_existence(self):
        record=self.run_check('pass')
        artifact=self.root/'run'/record['results'][0]['evidence'][0]['ref']
        self.assertEqual('GO',qa.recommendation(record,'RC1',self.root/'run')[0])
        artifact.unlink()
        self.assertEqual('HOLD',qa.recommendation(record,'RC1',self.root/'run')[0])
