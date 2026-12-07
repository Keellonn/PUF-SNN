"""Focused standard-library contracts; no scientific module or stream use."""
import ctypes
from ctypes import wintypes
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src/python"), str(ROOT / "tools")]
from puf_snn.experiments import shared_noise_final_contracts_v1 as contracts
import shared_noise_candidate_ops_v1 as candidate
import shared_noise_windows_ops_v1 as ops
import run_shared_noise_final_candidate_v1 as cli


def artificial_signer():
    """Ephemeral CNG test key, never retained or used for a real release."""
    api = ctypes.WinDLL("bcrypt")
    handle = ctypes.c_void_p
    api.BCryptOpenAlgorithmProvider.argtypes = [ctypes.POINTER(handle), wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.ULONG]
    api.BCryptGenerateKeyPair.argtypes = [handle, ctypes.POINTER(handle), wintypes.ULONG, wintypes.ULONG]
    api.BCryptFinalizeKeyPair.argtypes = [handle, wintypes.ULONG]
    api.BCryptExportKey.argtypes = [handle, handle, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.ULONG,
                                   ctypes.POINTER(wintypes.ULONG), wintypes.ULONG]
    api.BCryptSignHash.argtypes = [handle, ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p,
                                  wintypes.ULONG, ctypes.POINTER(wintypes.ULONG), wintypes.ULONG]
    api.BCryptDestroyKey.argtypes = [handle]
    api.BCryptCloseAlgorithmProvider.argtypes = [handle, wintypes.ULONG]
    algorithm, key, size = handle(), handle(), wintypes.ULONG()
    for status in (api.BCryptOpenAlgorithmProvider(ctypes.byref(algorithm), "RSA", None, 0),
                   api.BCryptGenerateKeyPair(algorithm, ctypes.byref(key), 3072, 0),
                   api.BCryptFinalizeKeyPair(key, 0)):
        if status != 0:
            raise RuntimeError("artificial-CNG-key-refused")
    api.BCryptExportKey(key, None, "RSAPUBLICBLOB", None, 0, ctypes.byref(size), 0)
    blob = ctypes.create_string_buffer(size.value)
    if api.BCryptExportKey(key, None, "RSAPUBLICBLOB", blob, len(blob), ctypes.byref(size), 0) != 0:
        raise RuntimeError("artificial-CNG-export-refused")
    class Padding(ctypes.Structure):
        _fields_ = [("algorithm", wintypes.LPCWSTR)]
    def sign(body):
        digest = contracts.digest(body)
        hashed, padding = ctypes.create_string_buffer(bytes.fromhex(digest)), Padding("SHA256")
        api.BCryptSignHash(key, ctypes.byref(padding), hashed, 32, None, 0, ctypes.byref(size), 2)
        signature = ctypes.create_string_buffer(size.value)
        if api.BCryptSignHash(key, ctypes.byref(padding), hashed, 32, signature, len(signature), ctypes.byref(size), 2) != 0:
            raise RuntimeError("artificial-CNG-signature-refused")
        return dict(body=body, content_sha256=digest, signature=signature.raw[:size.value].hex())
    def close():
        api.BCryptDestroyKey(key)
        api.BCryptCloseAlgorithmProvider(algorithm, 0)
    return blob.raw, sign, close


class CandidateContractTests(unittest.TestCase):
    def test_unsigned_permit_helper_does_not_issue_authority(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp") as directory:
            path=Path(directory)/"body.json"
            binding=dict(plan_id=None,artificial_only=True)
            with patch.object(cli,"trust",return_value=(None,dict(binding=binding))):
                self.assertEqual(cli.entrypoint(['draft-permit','--trust-policy',contracts.TRUSTED_VERSION,'--release','artificial-only',
                    '--permit-hours','2','--record',str(path)]),0)
            value=contracts.read(path,contracts.CONTROL_LIMIT)
            self.assertEqual(value['binding'],binding);self.assertEqual(value['action'],'supervise-prepare')
            with self.assertRaises(ValueError):contracts.verify_authority(value,None)

    def test_trusted_gate_bytes_pending_decisions_and_saved_bindings(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp") as directory:
            root=Path(directory);gate=root/"gate.json";release=root/"release.json"
            now=datetime.now(timezone.utc).isoformat()
            decision=dict(status="accepted",accepted_by="ARTIFICIAL CONTRACT TEST",accepted_at=now,accepted_gates=list(contracts.GATES))
            contracts.write_new(gate,decision)
            roles={k:"S-1-5-fixture" for k in ("supervisor","setup","writer","retainer","pass-1","pass-2","acceptance")}
            value=dict(version=contracts.TRUSTED_VERSION,binding={},roles=roles,paths={},access=dict(trust_policy=contracts.TRUSTED_VERSION,operator_sid="S-1-5-fixture"),
                records={name:str(gate) for name in contracts.GATES},gates={name:dict(record=name,sha256=sha256(gate.read_bytes()).hexdigest()) for name in contracts.GATES})
            value["binding"]["release_context_sha256"]=contracts.digest({k:value[k] for k in ("gates","roles","paths","access","records")})
            contracts.write_new(release,contracts.researcher_record(value,"ARTIFICIAL CONTRACT TEST",now))
            with patch.object(contracts,"saved_calibration",return_value={}) as saved:
                self.assertEqual(contracts.verified_release(release,None),value);saved.assert_called_once()
            with self.assertRaises((KeyError,ValueError)):contracts.verified_release(release,None)
            gate.write_bytes(gate.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"decision-bytes-conflict"):contracts.verified_release(release,None)
            decision["status"]="pending";gate.write_bytes(contracts.canonical(decision))
            for row in value["gates"].values():row["sha256"]=sha256(gate.read_bytes()).hexdigest()
            value["binding"]["release_context_sha256"]=contracts.digest({k:value[k] for k in ("gates","roles","paths","access","records")})
            other=root/"pending.json";contracts.write_new(other,contracts.researcher_record(value,"ARTIFICIAL CONTRACT TEST",now))
            with self.assertRaisesRegex(ValueError,"genuine-recorded-gate-decision-required"):contracts.verified_release(other,None)

    def test_trusted_researcher_is_explicit_integrity_record_not_rsa(self):
        body=dict(version=contracts.TRUSTED_VERSION,artificial_only=True)
        record=contracts.researcher_record(body,"Artificial contract test",datetime.now(timezone.utc).isoformat())
        self.assertEqual(contracts.verify_authority(record,None),body)
        with self.assertRaises(ValueError): contracts.verify_authority(record,b"not-a-public-blob")
        record["researcher"]="changed"
        with self.assertRaises(ValueError): contracts.verify_authority(record,None)
        with self.assertRaises(ValueError):
            contracts.researcher_record(dict(version=contracts.VERSION),"Artificial",datetime.now(timezone.utc).isoformat())

    def test_trusted_permit_consumption_and_no_version_mix(self):
        now=datetime.now(timezone.utc)
        body=dict(version=contracts.TRUSTED_VERSION,authorization_id="c"*64,action="artificial-only",binding=dict(fixture=True),
                  not_before=(now-timedelta(seconds=1)).isoformat(),expires=(now+timedelta(minutes=1)).isoformat())
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp") as directory:
            root=Path(directory); path=root/"permit.json"; ledger=root/"ledger";ledger.mkdir()
            contracts.write_new(path,contracts.researcher_record(body,"Artificial test",now.isoformat()))
            with self.assertRaises(ValueError): contracts._claim_permit(body,binding=body["binding"],action="artificial-only",ledger=ledger)
            contracts.consume(path,None,binding=body["binding"],action="artificial-only",ledger=ledger)
            with self.assertRaises(FileExistsError): contracts.consume(path,None,binding=body["binding"],action="artificial-only",ledger=ledger)

    def test_trusted_roles_cannot_claim_admin_separation(self):
        roles={k:"S-1-5-fixture" for k in ("supervisor","setup","writer","retainer","pass-1","pass-2","acceptance")}
        value=dict(roles=roles,access=dict(trust_policy=contracts.TRUSTED_VERSION,operator_sid="S-1-5-fixture"))
        contracts.validate_operator(value)
        roles["writer"]="different"
        with self.assertRaises(ValueError): contracts.validate_operator(value)

    @unittest.skipUnless(os.name == "nt", "Windows process exit handles")
    def test_real_exit_handle_retains_nonzero_after_done_signal(self):
        child=subprocess.Popen([sys._base_executable,"-B","-c","import time,sys; time.sleep(.5); sys.exit(17)"],creationflags=subprocess.CREATE_NO_WINDOW)
        owner=candidate.ObservedProcess(ops.process_identity(child.pid))
        try:
            self.assertIsNone(owner.code());self.assertEqual(child.wait(timeout=5),17);self.assertEqual(owner.code(),17)
        finally: owner.close()

    def test_bounded_malformed_truncated_and_duplicate_refusal(self):
        for raw, limit in ((b'{"x":1}', 6), (b'{"x":', 100), (b'{"x":1,"x":2}', 100),
                           (b'{"x":NaN}', 100), (b'{"x":1e999}', 100), (b'', 100)):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                contracts.parse(raw, limit)

    def test_authentication_and_stream_canonical_identity(self):
        value = {"fixture": [1, None, "\u00e9", 1.5]}
        self.assertEqual(contracts.digest(value), sha256(contracts.canonical(value)).hexdigest())
        signed = contracts.envelope(value, b"A"*32)
        self.assertEqual(contracts.authenticate(signed, b"A"*32), value)
        with self.assertRaises(ValueError):
            contracts.authenticate(signed, b"B"*32)
        signed["body"]["fixture"].append(2)
        with self.assertRaises(ValueError):
            contracts.authenticate(signed, b"A"*32)

    def test_reader_cap_and_interruption_precede_parsing(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp", prefix="fixture-reader-") as directory:
            path = Path(directory)/"record.json"
            path.write_bytes(b'{}')
            with self.assertRaises(ValueError):
                contracts.read(path, 1)
            path.with_name("record.json.pending").write_bytes(b"uncertain")
            with self.assertRaises(ValueError):
                contracts.read(path, 100)

    def test_single_use_binding_expiry_and_consumption_residue(self):
        now = datetime.now(timezone.utc)
        binding = dict(fixture_only="artificial-single-use-contract")
        permit = dict(version=contracts.VERSION, authorization_id="a"*64, action="artificial-only",
            binding=binding, not_before=(now-timedelta(seconds=1)).isoformat(), expires=(now+timedelta(minutes=1)).isoformat())
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp", prefix="fixture-claims-") as directory:
            ledger = Path(directory)
            with self.assertRaises(ValueError):
                contracts._claim_permit(permit, binding=dict(other=True), action="artificial-only", ledger=ledger, now=now)
            self.assertEqual(list(ledger.iterdir()), [])
            with self.assertRaises(ValueError):
                contracts._claim_permit(permit, binding=binding, action="artificial-only", ledger=ledger, now=now+timedelta(hours=1))
            contracts._claim_permit(permit, binding=binding, action="artificial-only", ledger=ledger, now=now)
            with self.assertRaises(FileExistsError):
                contracts._claim_permit(permit, binding=binding, action="artificial-only", ledger=ledger, now=now)
            self.assertEqual(len(list(ledger.glob('*.json'))), 1)
            self.assertEqual(len(list(ledger.glob('*.pending'))), 1)

    @unittest.skipUnless(os.name == "nt", "Windows CNG only")
    def test_public_authority_verification_and_one_use(self):
        blob, sign, close = artificial_signer()
        self.addCleanup(close)
        value = sign(dict(fixture="artificial-public-signature-only"))
        self.assertEqual(contracts.verify_authority(value, blob), value["body"])
        value["body"]["fixture"] = "altered"
        with self.assertRaises(ValueError):
            contracts.verify_authority(value, blob)
        now=datetime.now(timezone.utc)
        binding=dict(artificial_contract_only=True)
        permit=dict(version=contracts.VERSION,authorization_id="b"*64,action="artificial-only",binding=binding,
                    not_before=(now-timedelta(seconds=1)).isoformat(),expires=(now+timedelta(minutes=1)).isoformat())
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp",prefix="fixture-public-permit-") as directory:
            root=Path(directory)
            ledger=root/"ledger";ledger.mkdir()
            path=root/"artificial-permit.json"
            contracts.write_new(path,sign(permit))
            contracts.consume(path,blob,binding=binding,action="artificial-only",ledger=ledger)
            with self.assertRaises(FileExistsError):
                contracts.consume(path,blob,binding=binding,action="artificial-only",ledger=ledger)
        value = sign(dict(fixture="artificial-public-signature-only"))
        value["signature"] = "00"*(len(value["signature"])//2)
        with self.assertRaises(ValueError):
            contracts.verify_authority(value, blob)

    def test_final_entry_refuses_before_scientific_imports(self):
        for role in ("prepare-final", "supervise-final", "execute-final", "retain-final", "reconcile-final", "accept-final"):
            with patch.object(cli, "trust", side_effect=ValueError("no-real-release")):
                self.assertEqual(cli.entrypoint([role]), 3)

    def test_all_resource_boundaries_are_refusals(self):
        limits = candidate.FinalLimits()
        base = dict(elapsed=0, phase_elapsed=0, phase="writer", memory=dict(private_commit=0),
            host=dict(available_physical_bytes=limits.admission_physical, available_pagefile_bytes=limits.admission_commit),
            usage=dict(logical_bytes=0, files=0, allocated_4k_estimate=0), free=limits.admission_disk)
        limits.check(**base, admission=True)
        variants = [dict(elapsed=limits.total_seconds+1), dict(phase_elapsed=limits.writer_seconds+1),
            dict(memory=dict(private_commit=limits.process_commit+1)), dict(free=limits.disk_floor-1),
            dict(usage=dict(logical_bytes=limits.logical_bytes+1, files=0, allocated_4k_estimate=0)),
            dict(usage=dict(logical_bytes=0, files=limits.files+1, allocated_4k_estimate=0)),
            dict(usage=dict(logical_bytes=0, files=0, allocated_4k_estimate=limits.allocation_estimate+1)),
            dict(host=dict(available_physical_bytes=limits.physical_floor-1, available_pagefile_bytes=limits.commit_floor)),
            dict(host=dict(available_physical_bytes=limits.physical_floor, available_pagefile_bytes=limits.commit_floor-1))]
        for variant in variants:
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                limits.check(**dict(base, **variant))

    @unittest.skipUnless(os.name == "nt", "Native job commit only")
    def test_kernel_commit_cap_refuses_allocation(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp", prefix="fixture-job-memory-") as directory:
            gate = Path(directory)/"gate.json"
            script = """import ctypes,pathlib,sys,time
while not pathlib.Path(sys.argv[1]).exists(): time.sleep(.025)
try:
    value=ctypes.create_string_buffer(128*1024**2)
except (MemoryError,OSError):
    print('allocation-refused',flush=True)
else:
    print('UNEXPECTED-ALLOCATION',flush=True)
"""
            process = subprocess.Popen([sys._base_executable, "-B", "-c", script, str(gate)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            job = ops.OwnedProcessTree(process, process_memory=64*1024**2, job_memory=96*1024**2)
            try:
                gate.write_bytes(b'{}')
                out, err = process.communicate(timeout=15)
                self.assertNotIn("UNEXPECTED-ALLOCATION", out)
                self.assertTrue("allocation-refused" in out or process.returncode != 0)
            finally:
                job.close()

    @unittest.skipUnless(os.name == "nt", "Windows token/DACL inventory only")
    def test_real_token_and_descriptor_inventory(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp", prefix="fixture-dacl-") as directory:
            self.assertTrue(candidate.sid().startswith("S-1-"))
            self.assertEqual(len(candidate.security_identity(Path(directory))), 64)

    @unittest.skipUnless(os.name == "nt", "Native named Job only")
    def test_named_job_join_memory_query_and_existing_job_refusal(self):
        name = "Local\\PUF-SNN-fixture-"+uuid.uuid4().hex
        limits = replace(candidate.FinalLimits(), process_commit=64*1024**2, tree_commit=96*1024**2)
        sddl = "D:P(A;;GA;;;"+candidate.sid()+")"
        job = candidate.SharedJob(name, limits=limits, sddl=sddl)
        try:
            counters = job.memory()
            self.assertEqual(counters["process_commit_limit"], limits.process_commit)
            self.assertEqual(counters["job_commit_limit"], limits.tree_commit)
            with self.assertRaisesRegex(ValueError, "new-supervisor-job"):
                candidate.SharedJob(name, limits=limits, sddl=sddl)
            script = """import sys,ctypes
sys.path.insert(0,sys.argv[1])
from shared_noise_candidate_ops_v1 import SharedJob
job=SharedJob(sys.argv[2])
try: value=ctypes.create_string_buffer(128*1024**2)
except (MemoryError,OSError): print('allocation-refused',flush=True)
else: print('UNEXPECTED-ALLOCATION',flush=True)
"""
            child = subprocess.run([sys._base_executable,"-B","-c",script,str(ROOT/"tools"),name],
                capture_output=True,text=True,timeout=15,creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertNotIn("UNEXPECTED-ALLOCATION",child.stdout)
            self.assertIn("allocation-refused",child.stdout,child.stderr)
            self.assertGreater(job.memory()["peak_job_commit"],0)
        finally:
            job.close()

    @unittest.skipUnless(os.name == "nt", "Native aggregate commit only")
    def test_aggregate_job_commit_refuses_second_individually_bounded_process(self):
        name="Local\\PUF-SNN-fixture-"+uuid.uuid4().hex
        limits=replace(candidate.FinalLimits(),process_commit=80*1024**2,tree_commit=100*1024**2)
        job=candidate.SharedJob(name,limits=limits,sddl="D:P(A;;GA;;;"+candidate.sid()+")")
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp",prefix="fixture-aggregate-job-") as directory:
            root=Path(directory)
            script="""import ctypes,pathlib,sys,time
sys.path.insert(0,sys.argv[1])
from shared_noise_candidate_ops_v1 import SharedJob
job=SharedJob(sys.argv[2]); marker=pathlib.Path(sys.argv[3])
try: value=ctypes.create_string_buffer(40*1024**2)
except (MemoryError,OSError): marker.write_text('refused')
else:
    marker.write_text('allocated')
    deadline=time.monotonic()+15
    while not marker.with_suffix('.release').exists() and time.monotonic()<deadline: time.sleep(.025)
"""
            children=[]
            try:
                for i in range(2):
                    marker=root/(str(i)+".txt")
                    child=subprocess.Popen([sys._base_executable,"-B","-c",script,str(ROOT/"tools"),name,str(marker)],
                        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
                    children.append(child)
                    deadline=time.monotonic()+10
                    while not marker.exists() and child.poll() is None and time.monotonic()<deadline:
                        time.sleep(.025)
                    self.assertTrue(marker.exists())
                    self.assertEqual(marker.read_text(),"allocated" if i==0 else "refused")
                # The kernel refused the second allocation. Do not infer an
                # instantaneous peak bound from that refusal: assignment brings
                # preexisting commit and reported high-water can exceed the cap.
                self.assertEqual(job.memory()["job_commit_limit"],limits.tree_commit)
            finally:
                job.terminate()
                job.close()
                for child in children:
                    child.wait(timeout=15)

    @unittest.skipUnless(os.name == "nt", "Native shared Job lifetime only")
    def test_shared_job_supervisor_handle_loss_kills_joined_owner(self):
        name="Local\\PUF-SNN-fixture-"+uuid.uuid4().hex
        job=candidate.SharedJob(name,limits=candidate.FinalLimits(),sddl="D:P(A;;GA;;;"+candidate.sid()+")")
        with tempfile.TemporaryDirectory(dir=ROOT/"tmp",prefix="fixture-job-owner-loss-") as directory:
            ready=Path(directory)/"ready"
            script="""import pathlib,sys,time
sys.path.insert(0,sys.argv[1])
from shared_noise_candidate_ops_v1 import SharedJob
job=SharedJob(sys.argv[2]); assert job.handle is None
pathlib.Path(sys.argv[3]).write_text('ready')
time.sleep(45)
"""
            process=subprocess.Popen([sys._base_executable,"-B","-c",script,str(ROOT/"tools"),name,str(ready)],
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                deadline=time.monotonic()+10
                while not ready.exists() and process.poll() is None and time.monotonic()<deadline: time.sleep(.025)
                self.assertTrue(ready.exists())
                job.close()
                self.assertIsNotNone(process.wait(timeout=10))
            finally:
                job.close()
                if process.poll() is None:
                    process.kill();process.wait(timeout=10)


if __name__ == "__main__":
    unittest.main(verbosity=2, failfast=True)
