# Final correlated-noise experiment: execution

**Owner:** Will Wallace  
**Updated:** December 6, 2026.  
**Status:** Proposed frozen candidate awaiting faculty review; not accepted, authorized or executed.

The [Week 11 specification](../week11/week11-final-correlated-noise-study-specification-v1-proposed.md) governs science. The [implementation reference](final-experiment-implementation.md) records architecture and qualification. This is the current operational procedure; archived RSA/account-provisioning runbooks retain their historical scope.

## Execution overview and prerequisites

The unchanged design has 120 simulated devices, 20 groups of six, six conditions, 50 matched trials, three policies, 36,000 blocks and 108,000 attempts. Calibration sigma .15 is adopted for planning. William Wallace's December 6 acknowledgment is recorded and verified; final evaluation remains disabled. Exact bindings appear in the [calibration brief](../week11/week11-calibration-provenance-decision-brief-v1-proposed.md).

Scientific acceptance, technical release, admission, preparation and execution are distinct. Faculty must accept the design/estimands/secondary registry and dispose of the separately disclosed Task 14 scheduling-stream deviation. The researcher must accept the proposed trust, durability, checkpoint, synthetic-truth-retention and resource policies, preserve technical review evidence, and personally record each release and single-use decision. No faculty signature, researcher approval or final authority is supplied here.

## Proposed trusted-researcher policy

Select `shared-noise-final-trusted-researcher-v2-proposed` explicitly. One existing Windows user operates separate supervisor, setup, writer, live-retainer, pass-1, pass-2 and acceptance processes. All roles bind the same actual SID. No additional accounts, administrative custodian, ACL changes or external RSA key are required. Same-user processes provide computational separation, not independent administrative custody or resistance to the trusted user/administrator.

The existing [contracts](../../src/python/puf_snn/experiments/shared_noise_final_contracts_v1.py), [adapter](../../src/python/puf_snn/experiments/shared_noise_final_candidate_v1.py), [supervisor](../../tools/shared_noise_candidate_ops_v1.py) and [CLI](../../tools/run_shared_noise_final_candidate_v1.py) are reused. Original RSA/SID/DACL policy `shared-noise-final-release-candidate-v1` remains available; its requirements cannot be mixed with v2 or claimed satisfied by same-user evidence.

V2 decisions are closed named/dated SHA-256 integrity records, not signatures. All 14 gate labels remain. Accepted gate files bind their actual decision maker, aware timestamp, accepted gate names and supporting bytes. Hashes do not prove the truth of a human decision. Keep real faculty acceptance separately; never mark a pending choice accepted to launch.

Retained protections include exact source/config/runtime/host/run/output/prepared-artifact identities; disjoint safe paths and single-link files; exclusive creation; irreversible single-use claims; separate random custody/anchor/receipt HMAC keys; start-before-work and evidence-before-completion; persistent journals; incremental plus terminal full verification; two full fresh-process replays and exact population agreement; native Job supervision; first-fault stopping; incomplete-evidence preservation; and supervisor-only `FINAL_COMPLETE.json`.

## Native Windows environment and durability policy

Use existing native CPython 3.12.4 `.venv` on fixed local NTFS. Retained versions include numpy 2.5.3, galois 0.4.11, numba 0.67.0, llvmlite 0.49.0 and jsonschema 4.26.0. Candidate metadata preserves actual artifacts/import origins/settings; it does not establish exhaustive native-library closure.

Apply this block in **every ordinary PowerShell terminal**, including supervisor. Direct base-interpreter invocation uses the existing repository handoff to preserve the same venv. Launching a new venv redirector for each role can place them in incompatible parent Jobs: the first join succeeds, later replay fails with error 5. Targeted actual-process qualification verified the corrected handoff. See [Microsoft's Job hierarchy requirements](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject).

```powershell
Set-Location -LiteralPath 'C:\PUF+SNN_SharedRepo\PUF-SNN'
$VenvPython = (Resolve-Path '.venv\Scripts\python.exe').Path
$Python = & $VenvPython -B -c 'import sys; print(sys._base_executable)'
if ($LASTEXITCODE -ne 0) { throw 'Interpreter inspection failed' }
$env:__PYVENV_LAUNCHER__ = $VenvPython
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:NUMBA_NUM_THREADS = '1'
$FinalTool = 'tools/run_shared_noise_final_candidate_v1.py'
$Policy = 'shared-noise-final-trusted-researcher-v2-proposed'
& $Python -B -c 'import sys; print(sys.executable, sys.prefix, sys.base_prefix)'
if ($LASTEXITCODE -ne 0) { throw 'Venv handoff failed' }
```

Confirm executable/prefix identify the reviewed `.venv` and base path matches its recorded interpreter. These settings are terminal-local. Use exact reviewed source/runtime paths; copying an archive elsewhere does not automatically make it an executable release.

Proposed `windows-file-sync-v1` uses binary write/flush/fsync/exclusive hard-link publication. Pending residue is a fault. Directory sync is a Windows no-op: process-interruption qualification does not establish directory-entry persistence or physical power-loss survival. Proposed `incremental-segments-terminal-full-v1-proposed` checks new segments/predecessors and comprehensively rechecks historical evidence at terminal and both replays. Historical corruption can be detected later than the next checkpoint. Both limitations need researcher/technical acceptance.

## Source code and runtime freeze

The proposed exact-byte package is `tmp/final-operational-closeout/proposed-freeze/`. External `candidate.json` identifies its preserved `members/`, `source-snapshot.json` and SHA-256 manifest; generated metadata stays outside its own members. This is a review identity, not authority. Copy/backup the complete private package and verify hashes; ignored `tmp` is not durable backup.

Qualification-007 stays under source identity `bb4622e193848f350a87f90403524521577cc187defa6e58af3efade2f73c0c0`: 628 tests, 626 passes, two expected skips, zero failures/errors, accepted 18/180 demonstrations. At entry, only Week 11 specification bytes differed among its 62 files; seven runtime artifacts matched. Closeout changes four operational members plus that document. Science/configuration/seeds/analysis and dependency artifacts remain unchanged. Exact differences are in `qualification-applicability.json` beside the package.

Targeted validation supplements rather than relabels this evidence. The guarded actual-process 18 fixture passed live retention, two complete replays, matching population `2a757531ca3238f50829fb07bdcfa3be8a92fa4e27b728fbb828f29860f4bc09`, and five zero exits. Each replay regenerated 24 readings, 12 trial decodes and one reference/helper/enrollment check. Operator-stop and nonzero-exit-after-done probes stopped with incomplete evidence. Earlier Job-launch and exit-wait refusals are retained. No final allocation validator was relaxed or reserved stream/bootstrap consumed. This qualifies changed trusted-process mechanisms at fixture scale, not full-scale execution, final admission or administrative independence. Exact focused tests and the separate agent review accompany the package.

After faculty review, preserve a separate named/dated acceptance record referring to the candidate identity. Do not edit scientific members merely to change status flags: the configuration's planning/false-authority flags remain reviewed bytes, with the versioned final adapter and genuine release records governing actions. Any material scientific/source/runtime change needs a new candidate and appropriate review. After authorized preparation, add a separate supplement with actual plan/catalog/anchor and raw `run.json`/`plan.json` identities without editing the accepted source snapshot.

The requested Week 11 faculty-review/readiness document remains absent; the researcher reserved locating it. It has not been invented. Use the scientific specification and these two Week 12 references as primary review documents.

## Computational resource requirements

The complete-path extrapolation is **16.64 h unpadded / 33.27 h doubled**, already including checkpoint retention/terminal verification and both replay transports. Do not add replay costs again. Retire the earlier 36-hour allowance.

Reserve **48 h for the supervised study**: setup/start checks <=2 h; writer including retention/terminal verification <=16 h; each full replay <=12 h; acceptance/statistical analysis/finalization <=2 h. Phase ceilings sum to 44 h, leaving 4 h total-clock contingency without waiving phase ceilings. Every wait counts. Preparation is separately <=2 h before prepared-artifact review; verified backup separately <=2 h afterward. Human review adds calendar time outside these clocks. The doubled estimate is a feasibility comparison within the reservation, not extra phase charges or a guaranteed bound. Permit expiry can stop sooner.

- Native process / aggregate Job commit: **6 / 13 GiB**.
- Admission available physical AND system commit: **16 / 16 GiB**; runtime floors **8 / 3 GiB**.
- Free disk admission / runtime floor: **56 / 16 GiB**, reviewed fixed NTFS volume.
- Evidence stops: **12 GiB logical, 16 GiB rounded data, 900,000 files**.
- Expected evidence: approximately **650,000 files, 4–6 GiB logical or 6–8 GiB rounded data**, plus **2 GiB filesystem metadata**. Logical/rounded data estimates describe the same data and are not additive.
- Serialized run metadata **224 MiB**, each receipt **112 MiB**, control/decision input **4 MiB**.
- Backup destination reserve **18 GiB**, separate <=2 h verified-copy window. Same-volume backup consumes additional admission headroom.

The December 6 read-only closeout observation (`host.json`, UTC date December 7) found 31.84 GiB installed RAM, **20.23 GiB available physical, 18.29 GiB available commit, 55.60 GiB free disk**, local fixed NTFS. Physical/commit passed then; disk was about **0.40 GiB short**. Automatic pagefile management was enabled. No system, permission or pagefile setting changed. Recheck after package creation and immediately before launch; this is not a reservation.

Simplest resolution: personally move unrelated expendable files off C:, preserving every research/evidence artifact, to obtain comfortably more than 56 GiB free and separately verify 18 GiB at the backup destination. Do not delete qualification/calibration evidence. Current commit does not indicate a pagefile change. Close memory-heavy applications and recheck.

If commit later fails: close applications, restart if necessary, reopen required terminals and rerun preflight. If still below 16 GiB, the researcher may open `SystemPropertiesAdvanced.exe` → Performance **Settings → Advanced → Virtual memory → Change**, retain/enable **Automatically manage paging file size for all drives**, confirm and restart if prompted, then remeasure. If already automatic and still insufficient, stop for a reviewed resource resolution rather than guessing a custom size or lowering thresholds.

Native tests/sampling do not establish instantaneous total-RAM bounds. A historical probe exceeded a nominal aggregate high-water test cap; its cause remains unestablished. Full-scale filesystem/cache/load/reporting transients remain unmeasured. Counters/stable inventories are not disk quotas. Arrange operator coverage, awake/power conditions and backup throughput before release.

## Genuine decisions and unsigned release assembly

Everything below is a **post-acceptance procedure**, not authority now. Variables denote real reviewed paths, never placeholder approvals. Keep actual faculty scientific acceptance/dispositions and the separate technical review. Create accepted gate JSON only for genuinely accepted items: `status:"accepted"`, real `accepted_by`, aware `accepted_at`, `accepted_gates` listing precisely the decisions covered, candidate identity and supporting evidence paths/hashes. Pending choices remain pending.

The `source-runtime-freeze` record must also contain `snapshot`, exactly the object in candidate `source-snapshot.json`. The acknowledgment gate additionally contains `acknowledgment:{path,sha256}` and `audit:{path,sha256}` for the original acknowledgment and saved verification audit in the calibration brief. Static release checks verify these and current sealed file hashes without rerunning calibration. Other gates cover the actual scientific/reporting, durability, checkpoint, resources, trusted access, independent review, 18/180 and regressions evidence. The reviewing agent is not faculty acceptance.

Create `$PreparationGateMap`: JSON with exactly the 14 gate names returned by `describe-contract`, mapping each to its actual accepted record's absolute path. One actual record may cover several gates if it lists them. Save strict UTF-8 JSON without BOM, duplicate keys or nonfinite numbers. Choose a fresh workspace under repository `tmp`; final run IDs use `week9-shared-noise-final-v1-` plus 1–64 lowercase alphanumeric/hyphen characters, first alphanumeric.

```powershell
& $Python -B $FinalTool describe-contract --trust-policy $Policy
if ($LASTEXITCODE -ne 0) { throw 'Contract inspection failed' }
& $Python -B $FinalTool draft-release --trust-policy $Policy --decision-body $PreparationGateMap --workspace $FreshPreparationWorkspace --run-id $FreshRunId --record $PreparationDraft
if ($LASTEXITCODE -ne 0) { throw 'Unsigned draft refused; preserve residue' }
& $Python -B $FinalTool record-researcher-decision --trust-policy $Policy --decision-body $PreparationDraft --record $PreparationRelease
if ($LASTEXITCODE -ne 0) { throw 'No preparation release recorded' }
& $Python -B $FinalTool draft-permit --trust-policy $Policy --release $PreparationRelease --permit-hours 2 --record $PreparationPermitBody
if ($LASTEXITCODE -ne 0) { throw 'Unsigned preparation permit refused' }
& $Python -B $FinalTool record-researcher-decision --trust-policy $Policy --decision-body $PreparationPermitBody --record $PreparationPermit
if ($LASTEXITCODE -ne 0) { throw 'No preparation permit recorded' }
```

`draft-release` creates only unsigned identities, separate empty protected/anchor/ledger/control roots, three random integrity keys and a fresh named Job descriptor for the actual SID. No scientific plan/enrollment is generated. All five roots are disjoint on one fixed NTFS volume; final output is `results/week-9/will/shared-noise-final-v1/<run_id>/bundle`. Keep the workspace privately. `draft-permit` supplies a fresh OS-random 64-hex ID, exact release binding, aware validity times and appropriate action. Drafts are never authority. Personally inspect the full body printed by `record-researcher-decision`, enter the actual name and type `RECORD THIS DECISION` only when correct; noninteractive recording is refused. Outputs are exclusive.

Two v2 decisions suffice: preparation `supervise-prepare`, then execution `execute-complete-study`. Supervisor consumes preparation before work; setup verifies that exact consumed claim and live bound supervisor, rather than consuming another permit. V1 retains its separate setup permit. Interrupted claims remain consumed.

## Stage A: separately authorized preparation

Supervisor terminal:

```powershell
& $Python -B $FinalTool final-preflight --trust-policy $Policy --release $PreparationRelease
if ($LASTEXITCODE -ne 0) { throw 'Preparation admission refused' }
& $Python -B $FinalTool check-authorization --trust-policy $Policy --release $PreparationRelease --permit $PreparationPermit
if ($LASTEXITCODE -ne 0) { throw 'Permit inspection refused' }
& $Python -B $FinalTool supervise-prepare --trust-policy $Policy --release $PreparationRelease --permit $PreparationPermit
if ($LASTEXITCODE -ne 0) { throw 'Preparation incomplete; preserve everything' }
```

While it is live, separate same-user setup terminal with the environment block:

```powershell
& $Python -B $FinalTool prepare-final --trust-policy $Policy --release $PreparationRelease --permit $PreparationPermit
if ($LASTEXITCODE -ne 0) { throw 'Setup refused; preserve residue' }
```

Wait for **both zero exits**. Run `prepared-identities --trust-policy $Policy --release $PreparationRelease`. Review `PREPARED_INCOMPLETE_PENDING_EXECUTION_REVIEW`, zero runtime attempts, actual plan/allocation/seed mapping, protected catalog, initial journal/anchor and raw prepared-artifact hashes before continuing.

Create **new** accepted execution gate files/map `$ExecutionGateMap`, preserving every preparation record. The new source-freeze record has the same snapshot plus reviewed `prepared_artifacts` from `prepared.json`. Never edit already hash-bound preparation records. Use a fresh execution workspace/control/Job; the draft reuses prepared scientific roots, keys and ledger:

```powershell
& $Python -B $FinalTool draft-release --trust-policy $Policy --decision-body $ExecutionGateMap --workspace $FreshExecutionWorkspace --prepared-release $PreparationRelease --record $ExecutionDraft
if ($LASTEXITCODE -ne 0) { throw 'Prepared execution draft refused' }
& $Python -B $FinalTool record-researcher-decision --trust-policy $Policy --decision-body $ExecutionDraft --record $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'No execution release recorded' }
& $Python -B $FinalTool draft-permit --trust-policy $Policy --release $ExecutionRelease --permit-hours 48 --record $ExecutionPermitBody
if ($LASTEXITCODE -ne 0) { throw 'Unsigned execution permit refused' }
& $Python -B $FinalTool record-researcher-decision --trust-policy $Policy --decision-body $ExecutionPermitBody --record $ExecutionPermit
if ($LASTEXITCODE -ne 0) { throw 'No execution permit recorded' }
```

`check-authorization` inspects binding/expiry without consumption; action, not-before and reuse eligibility are enforced on consumption before work. Preflight/draft success never authorizes science.

## Stage B: manually supervised final study

Supervisor terminal after prepared-artifact acceptance:

```powershell
& $Python -B $FinalTool final-preflight --trust-policy $Policy --release $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'Execution admission refused' }
& $Python -B $FinalTool supervise-final --trust-policy $Policy --release $ExecutionRelease --permit $ExecutionPermit
if ($LASTEXITCODE -ne 0) { throw 'Study incomplete; preserve every artifact' }
```

While supervisor stays live, start these in separate same-user terminals with the same environment/release:

```powershell
# Writer terminal
& $Python -B $FinalTool execute-final --trust-policy $Policy --release $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'Writer failed; stop progression' }
```

```powershell
# Retainer terminal
& $Python -B $FinalTool retain-final --trust-policy $Policy --release $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'Retainer failed; stop progression' }
```

Retainer may start first. Writer waits for readiness; one live retainer serves checkpoint zero plus 211 segment checkpoints. Wait for both successful exits and supervisor `writer.exited.json`/`retainer.exited.json`. Then run fresh processes sequentially, waiting for each zero exit and its supervisor exit record before starting the next:

```powershell
$ExecutionControl = (Get-Content -LiteralPath $ExecutionRelease -Raw | ConvertFrom-Json).body.paths.control
function Wait-ReviewedExit([string] $Role) {
    $Deadline = (Get-Date).AddSeconds(60)
    $ExitRecord = Join-Path $ExecutionControl "$Role.exited.json"
    while (-not (Test-Path -LiteralPath $ExitRecord)) {
        if ((Get-Date) -gt $Deadline -or (Test-Path -LiteralPath (Join-Path $ExecutionControl 'supervisor-stop.json')) -or (Test-Path -LiteralPath (Join-Path $ExecutionControl 'stop-request.json'))) { throw 'Exit confirmation missing or supervision stopped' }
        Start-Sleep -Seconds 1
    }
    if ((Get-Content -LiteralPath $ExitRecord -Raw | ConvertFrom-Json).exit_code -ne 0) { throw 'Worker exit unsuccessful' }
}
Wait-ReviewedExit 'writer'
Wait-ReviewedExit 'retainer'
& $Python -B $FinalTool reconcile-final --pass-id pass-1 --trust-policy $Policy --release $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'Pass 1 refused' }
Wait-ReviewedExit 'pass-1'
& $Python -B $FinalTool reconcile-final --pass-id pass-2 --trust-policy $Policy --release $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'Pass 2 refused' }
Wait-ReviewedExit 'pass-2'
& $Python -B $FinalTool accept-final --trust-policy $Policy --release $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'Acceptance refused; preserve incomplete run' }
```

If an exit record has not appeared, wait. A prematurely refused role claim is retained and cannot be relaunched. The supervisor remains live through analysis/finalization and must exit successfully too. CLI success is 0, syntax error 2, caught refusal/interruption 3. Worker zero alone never certifies completion.

## Monitoring and interruption handling

Use actual control paths for `Get-Content -Raw` on usage files, `supervisor-live.json`, sealed `progress`, and `supervision.json`/`supervisor-stop.json`. Approximately one-second checks cover real owner identities, native process/Job memory, host headroom, disk, counters, time and stop state; peaks and 120 recent samples are retained. Full inventories occur at boundaries, not recurring recursive scans. Diagnostics are not scientific acceptance.

```powershell
& $Python -B $FinalTool stop-final --trust-policy $Policy --release $ExecutionRelease
if ($LASTEXITCODE -ne 0) { throw 'Stop request refused; use owning supervisor and confirm termination' }
```

Use the preparation release during preparation, or Ctrl+C in the owning supervisor. A stop request is not termination confirmation: verify actual exits. Workers join the native Job before numerical imports/work, then close join handles; owner-handle loss kills joined processes. Never target unrelated Python processes or stale PID files.

Stop at first infrastructure/numerical/integrity/source/runtime/resource/authorization fault, lost retainer, expired permit or operator request. Ordinary D/I/W, retrieval/verifier/admission/session refusals remain observations. No outcome-driven stopping. Preserve consumed permits, role claims, pending files, partial evidence/anchors/diagnostics, known work and possible unrecorded work. No retry, resume, replacement observation, reseed, context restoration, repair or mid-run cap increase. Interrupted/uncertain runs cannot enter final analysis. A future restart needs separate reviewed incident disposition/new identities; it is not authorized here.

## Complete reconciliation and acceptance

Writer/retainer comprehensively verify terminal evidence. Each fresh replay checks all 120 references/helpers/enrollment checks, 144,000 readings, 72,000 trial decodes, 108,000 protocol records, exact 36,000-block/108,000-attempt allocation/order, source-record hashes, original custody/retrieval evidence, journals, complete anchors and reporting. Replay is verification, not new sampling/handshakes.

Acceptance requires both authenticated receipts from distinct processes to agree exactly and match current evidence/anchors, with 120 devices and 50 trials per cell. Only then may analysis run. It writes `analysis.json`, `final-manifest.json` and authenticated `candidate-result.json` in execution control. Supervisor checks all five real zero exits, stable inventory/resources and candidate/manifest bindings, then exclusively writes **`FINAL_COMPLETE.json`** binding supervision. Done files, receipts or analysis alone are insufficient. Analysis candidates followed by supervision failure remain incomplete, not accepted final findings.

## Statistical analysis handoff

Only complete accepted reconciliation enables principal A(.90), signed Delta/fresh final rho0 contrasts, 10,000 paired whole-device resamples and separate 10,000 whole-group sensitivity resamples. Retain prespecified secondary intervals, C/D/I/W and T-null semantics, all denominators and undefined/zero-event handling. Timing remains cold-process descriptive and callbacks are not trained inference. No direct analysis shortcut exists.

## Experimental result preservation and current readiness

Preserve accepted source/runtime/candidate and later supplement; genuine releases/decisions/consumed permits; plan/run/catalog/anchors; every attempt/journal/segment; original protected truth/verifier/protocol evidence; both receipts; analysis/manifest/candidate; supervision/stop/final marker and incident records. Verify backup hashes. Private keys/credentials/payloads remain private; send faculty the review documents and identity/manifest, not secret material. Public seeds already limit synthetic credential secrecy.

Remaining requirements: scientific acceptance/dispositions, researcher policy/technical release, comfortable disk headroom and fresh preflight, separately authorized preparation, actual prepared-artifact review and distinct execution authorization. No reserved plan/devices/measurements/bootstrap or final authority were produced. The historical calibration edit cause and separate Task 14 scheduling deviation remain disclosed in existing historical/scientific records; calibration closure does not resolve either historical fact.
