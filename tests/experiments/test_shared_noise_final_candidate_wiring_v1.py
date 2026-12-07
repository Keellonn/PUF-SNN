"""Final phase wiring with isolated artificial identities and mocked authorities.

No real approval, reserved plan, source material, final RNG or final bootstrap is
created. These tests do not qualify a host or the integrated 18/180 pathway.
"""
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from puf_snn.experiments import shared_noise_final_candidate_v1 as final
from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
from puf_snn.experiments import shared_noise_final_evidence_v1 as ev
from puf_snn.experiments import shared_noise_final_plan_v1 as plan
from puf_snn.experiments import shared_noise_final_production_v1 as prod


class FinalAdapterWiringTests(unittest.TestCase):
    def test_unsigned_release_draft_preserves_gate_and_source_binding_without_planning(self):
        import run_shared_noise_final_candidate_v1 as cli
        import shared_noise_candidate_ops_v1 as ops
        from datetime import datetime,timezone
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory(dir=plan.ROOT/'tmp') as directory:
            root=Path(directory);(root/'tmp').mkdir()
            snapshot=dict(files={},environment={})
            decision=dict(status='accepted',accepted_by='ARTIFICIAL TEST ONLY',accepted_at=datetime.now(timezone.utc).isoformat(),accepted_gates=list(final.contract.GATES),snapshot=snapshot)
            gate=root/'gate.json';final.contract.write_new(gate,decision)
            mapping=root/'map.json';final.contract.write_new(mapping,{name:str(gate) for name in final.contract.GATES})
            output=root/'draft.json'
            args=SimpleNamespace(trust_policy=final.contract.TRUSTED_VERSION,decision_body=mapping,record=output,workspace=root/'tmp/release',prepared_release=None,run_id=plan.VERSION+'-artificial-only')
            with patch.object(cli,'ROOT',root),patch.object(prod,'current_snapshot',return_value=snapshot),patch.object(ops,'sid',return_value='S-1-5-artificial'):
                cli.draft_release(args)
            body=final.contract.read(output,final.contract.CONTROL_LIMIT)
            self.assertEqual(body['binding']['source_id'],final.contract.digest(snapshot))
            self.assertIsNone(body['binding']['plan_id']);self.assertIsNone(body['binding']['custody_id'])
            self.assertFalse(Path(body['paths']['run']).exists())
            self.assertEqual(set(body['roles'].values()),{'S-1-5-artificial'})
            with self.assertRaises(ValueError):final.contract.verify_authority(body,None)

    def test_trusted_file_access_keeps_safe_paths_and_cached_real_identity(self):
        import shared_noise_candidate_ops_v1 as ops
        with tempfile.TemporaryDirectory(dir=plan.ROOT/'tmp') as directory:
            root=Path(directory);path=root/'record.json';path.write_bytes(b'{}')
            release=final.Release.__new__(final.Release)
            release.ops=ops;release.paths=dict(control=str(root));release.trusted_operator=True
            release.operator_sid='S-1-5-artificial-test';release.value=dict(access=dict(operator_sid=release.operator_sid))
            with patch.object(ops,'sid',side_effect=AssertionError('per-access-whoami-forbidden')):
                release.check_access('control',directory=True);release.check_access('control',path)
                with self.assertRaises(ValueError):release.check_access('control',root.parent/'outside')
            release.operator_sid='wrong'
            with self.assertRaises(ValueError):release.check_access('control',path)

    def test_preparation_consumes_before_planner_and_source_factories(self):
        with tempfile.TemporaryDirectory(prefix="fixture-final-wiring-") as directory, ExitStack() as stack:
            root = Path(directory)
            protected = root/"protected"; protected.mkdir()
            config = plan.StudyConfig.from_dict(plan.read_json(plan.CONFIG_PATH.read_bytes()))
            snapshot = dict(files={},environment={})
            order = Mock()
            release = SimpleNamespace(role="setup", binding=dict(plan_id=None,custody_id=None,
                configuration_id=config.digest,run_id="fixture-artificial-run"),
                paths=dict(run=str(root/"run"),protected=str(protected),anchors=str(root/"artificial-anchors")),
                verify_source=lambda:snapshot,key_at=lambda name:b"x"*32,permit=order.permit)
            identity = dict(master_seed=86753091,population_id="fixture-group",device_id="fixture-device",
                            noise_domain_id="fixture-enrollment-v1",attempt_id=0)
            scheduled = dict(plan_sha256="b"*64,enrollments=[dict(noise_identity=identity,population_id="fixture-group",
                device_id="fixture-device",enrollment_id="fixture-device-enroll")])
            fake_index = SimpleNamespace(attempts={},plan_sha256="b"*64)
            stack.enter_context(patch.object(plan.StudyConfig,"load",return_value=config))
            order.attach_mock(stack.enter_context(patch.object(plan,"compile_plan",return_value=scheduled)),"planner")
            stack.enter_context(patch.object(final.recon.ScheduleIndex,"from_final_plan",return_value=fake_index))
            store = Mock()
            stack.enter_context(patch.object(final,"WindowsStore",return_value=store))
            stack.enter_context(patch.object(final.noise,"derive_seed",return_value=1))
            stack.enter_context(patch.object(final,"Random",return_value=SimpleNamespace(getrandbits=lambda n:0)))
            from puf_snn.puf import device,ro_puf
            from puf_snn import reconstruction
            from puf_snn.auth import credential_verifier
            fake_device=SimpleNamespace(device_id="fixture-device")
            helper=SimpleNamespace(enrollment_id="fixture-device-enroll",config=SimpleNamespace(version="fixture-bch"))
            order.attach_mock(stack.enter_context(patch.object(device,"create_device",return_value=fake_device)),"manufacture")
            stack.enter_context(patch.object(ro_puf,"generate_response",return_value=(0,)*64))
            stack.enter_context(patch.object(reconstruction,"enroll",return_value=helper))
            stack.enter_context(patch.object(credential_verifier.CredentialVerifierRecord,"enroll",return_value=object()))
            stack.enter_context(patch.object(final.recon,"EnrollmentMaterial",return_value=object()))
            stack.enter_context(patch.object(final.custody,"encode_enrollment",return_value=dict(artificial_only=True)))
            stack.enter_context(patch.object(prod,"_freeze"))
            def context(*args):
                return ev.JournalContext("fixture-wiring","fixture-wiring","fixture-source","a"*64,config.digest,"b"*64,"fixture-run")
            stack.enter_context(patch.object(final,"FinalJournalContext",side_effect=context))
            stack.enter_context(patch.object(final.FinalJournal,"header_builder",return_value=dict(artificial_header=True)))
            final.prepare(release,Path("fixture-permit-only"))
            self.assertEqual([c[0] for c in order.mock_calls], ["permit","planner","manufacture"])
            store.put.assert_called_once()
            self.assertTrue((root/"run/prepared.json").exists())
            self.assertFalse((root/"run/FINAL_COMPLETE.json").exists())

    def test_acceptance_uses_two_passes_current_evidence_and_two_mocked_bootstrap_domains(self):
        with tempfile.TemporaryDirectory(prefix="fixture-final-analysis-wiring-") as directory, ExitStack() as stack:
            control=Path(directory)
            records=[]
            for i in range(120):
                cells=tuple(analysis.DeviceCell(c,50,(50,0,0,0),(50,0,0,0),0,0,(50,0,0),
                    tuple((t,0,0) for t in range(50))) for c in analysis.CONDITIONS)
                records.append(analysis.DeviceRecord(f"fixture-d{i:03d}",f"fixture-g{i//6:02d}",cells))
            planned=SimpleNamespace(identity="fixture-artificial-attempt")
            rawrow=dict(artificial_record=True)
            binding=dict(artificial_only=True)
            observation=dict(artificial_observation=True)
            body=dict(binding=binding,observation=observation,retained_anchor_head="fixture-head",population_sha256="fixture-population",
                population=[dict(policy_attempt_id=planned.identity)],record_hashes={planned.identity:plan.object_digest(rawrow)},
                device_records=[asdict(r) for r in records],reporting=dict(device_cells=[],timings=[],interpretation="artificial-only"))
            for name in ("pass-1.json","pass-2.json"):
                (control/name).write_bytes(b'{"artificial_fixture":true}')
            release=SimpleNamespace(role="acceptance",binding=binding,paths=dict(control=str(control)),key_at=lambda _:b"v"*32)
            bundle=SimpleNamespace(custodian=SimpleNamespace(writer=False,index=SimpleNamespace(plan_sha256="fixture-plan")),
                bindings=(planned,), metadata=dict(configuration={}),io=ev.Durability("fixture-process-only"))
            stack.enter_context(patch.object(final.contract,"load_receipt",return_value=body))
            compared=stack.enter_context(patch.object(final.contract,"compare_receipts"))
            stack.enter_context(patch.object(prod,"observe",return_value=observation))
            stack.enter_context(patch.object(prod,"anchor_observations",return_value=iter(())))
            stack.enter_context(patch.object(final,"retention",return_value=SimpleNamespace(verify_chain=lambda _ :"fixture-head")))
            stack.enter_context(patch.object(prod,"inspect_segments",return_value=iter([(control,(planned,),None,None)])))
            stack.enter_context(patch.object(prod,"read",return_value=dict(source_record=rawrow)))
            stack.enter_context(patch.object(plan.StudyConfig,"from_dict",return_value=SimpleNamespace(digest="fixture-config")))
            seeds=stack.enter_context(patch.object(plan,"study_seed",side_effect=[1001,1002]))
            bootstrap=stack.enter_context(patch.object(analysis,"bootstrap",return_value=dict(artificial_no_draws=True)))
            final.accept_and_analyze(release,bundle)
            compared.assert_called_once()
            self.assertEqual([c.args[1] for c in seeds.call_args_list],["device-bootstrap","group-bootstrap-sensitivity"])
            self.assertEqual([c.kwargs["unit"] for c in bootstrap.call_args_list],["device","group"])
            self.assertTrue(all(c.kwargs["resamples"]==10000 for c in bootstrap.call_args_list))
            self.assertTrue((control/"candidate-result.json").exists())
            self.assertFalse((control/"FINAL_COMPLETE.json").exists())
