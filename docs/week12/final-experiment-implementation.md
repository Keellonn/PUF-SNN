# Final correlated-noise experiment: implementation

**Owner:** Will Wallace  
**Week:** 12
**Status:** Proposed frozen candidate awaiting faculty review; not authorized or executed
**Updated:** December 6, 2026.

The [Week 11 scientific specification](../week11/week11-final-correlated-noise-study-specification-v1-proposed.md) defines the proposed experiment. This document describes its software and validation evidence; [final experiment execution](final-experiment-execution.md) defines the operational procedure. Detailed equations, allocation rationale, calibration gates and statistical definitions remain in the specification.

## Implementation objectives
The implementation extends the simulated PUF authentication pipeline into a reproducible experiment: identical scientific conditions must be applied across credential-source policies, every outcome must be traceable to its planned inputs, and complete evidence must remain computationally manageable. The question remains neutral: how does measurement correlation change Majority-3's correct-credential reconstruction advantage?

The proposed allocation is **120 devices in 20 groups of six, six conditions, 50 matched trials per device/condition and three policies**, yielding **36,000 blocks and 108,000 attempts**. Four operating conditions use sigma .15 and rho 0/.50/.90/1; separate controls use sigma .10/rho0 and sigma .15/rho0 with a uniform offset. These are implemented in the [final configuration](../../configs/shared_noise_final_v1.json), whose planning-only status and false authorization flags remain intact. Sigma .15 is adopted following the completed full calibration audit; named researcher acknowledgment is complete in the [calibration selection brief](../week11/week11-calibration-provenance-decision-brief-v1-proposed.md).

## Experimental software architecture
| Component | Responsibility and implementation |
|---|---|
| Configuration and planning | [Planning contract](../../src/python/puf_snn/experiments/shared_noise_final_plan_v1.py) validates the fixed design, canonical identities, enrollment mapping, balanced policy order and shuffled matched blocks. [Config schema](../../schemas/shared-noise-final-config-v1.schema.json) and [plan schema](../../schemas/shared-noise-final-plan-v1.schema.json) define the serialized contracts. |
| Measurement and credential sources | [Correlated simulator](../../src/python/puf_snn/experiments/correlated_noise_v1.py), [measurement adapter](../../src/python/puf_snn/experiments/shared_noise_final_measurement_v1.py) and [persistent custodian](../../src/python/puf_snn/experiments/shared_noise_final_persistence_v1.py) provide indexed acquisitions and original stored-credential outcomes. |
| Reconstruction and authentication | [Credential reconstruction](../../src/python/puf_snn/reconstruction/credential.py) and [pipeline-v2](../../src/python/puf_snn/pipeline_v2.py) perform BCH recovery, independent verification, admission, mutual session confirmation and authenticated window release. |
| Execution and persistence | [Execution engine](../../src/python/puf_snn/experiments/shared_noise_final_execution_v1.py), [segmented production mechanisms](../../src/python/puf_snn/experiments/shared_noise_final_production_v1.py) and [journal contract](../../src/python/puf_snn/experiments/shared_noise_final_journal_v1.py) retain ordered attempts and stop on uncertainty. |
| Observation and reconciliation | [Incremental checkpoints](../../src/python/puf_snn/experiments/shared_noise_checkpoint_candidate_v1.py) independently retain verified prefixes; [reconciliation](../../src/python/puf_snn/experiments/shared_noise_final_reconciliation_v1.py) regenerates scientific inputs and checks recorded outcomes. |
| Analysis and final coordination | [Analysis](../../src/python/puf_snn/experiments/shared_noise_final_analysis_v1.py) and [reporting](../../src/python/puf_snn/experiments/shared_noise_final_reporting_v1.py) consume complete verified populations. The [final adapter](../../src/python/puf_snn/experiments/shared_noise_final_candidate_v1.py) connects these components behind external release gates and a [manual terminal interface](../../tools/run_shared_noise_final_candidate_v1.py). |

Planning establishes identities; preparation supplies protected enrollment; execution records actual source and protocol operations; separate reconciliation produces authenticated populations; acceptance checks current evidence before statistical handoff. The final adapter is distinct from the bounded nonfinal entry and the original production functions that still unconditionally refuse reserved execution. Their older refusal behavior is not evidence that the newer gated interface is absent.

## Acquisition, reconstruction and authentication integration
Each device has 128 simulated oscillators forming 64 adjacent comparison bits. Manufacturing offsets persist across conditions. Measurement noise combines an oscillator-specific shared Gaussian component scaled by `sigma sqrt(rho)` with independent reading noise scaled by `sigma sqrt(1-rho)`. Thus conditional marginal per-reading noise variance stays sigma squared as rho changes. The shared component is added to oscillator frequencies before comparison; it is not an artificial correlation applied to binary errors.

Within a matched block, Single-Read and Majority-3 use the same device/enrollment, shared disturbance and indexed reading zero. Separate readers perform actual acquisitions: **S reads once; M reads three times and votes once**. Both then reconstruct once using BCH(63,36,t=5), response positions 0..62 and a 32-bit credential plus four fixed padding bits. Stored-Provisioned retrieves the enrolled credential once, with no reading, vote, decode or fallback. Its reconstruction metrics are null, not zero failure.

At rho1 all three readings must agree and matched S/M reconstruction outcomes must agree; this permits nonzero absolute failure. The common-mode control aliases the entire operating-rho0 measurement identity while retaining distinct scheduled attempts. Its uniform -1/+1 perturbation must cancel in oscillator comparisons. Floating-point ordering changes are explicit numerical faults rather than scientific common-mode outcomes. The specification retains the exact boundary fixtures and acceptance criteria.

The complete attempt follows this sequence:

1. Publish its start, claim the original source invocation, and acquire/retrieve the credential source.
2. Reconstruct where applicable and classify evaluator-only correctness as C/D/I/W: correct, decoder failure, invalid format or wrong valid-format credential.
3. Independently verify any candidate against the enrolled verifier record and request admission. Evaluation truth cannot authorize a session. A rejected W remains a reconstruction failure; D/I ordinarily do not reach verification.
4. Establish fresh Authentication-v2 endpoint state with mutual confirmation. Only an eligible active session can verify the fixed sequence-zero, 120-sample window and deliver authorized recording callbacks.
5. Persist source/protocol observations and the attempt record before publishing completion.

Reconstruction correctness, verification, admission, active session, tested window, release and callback entry/completion are distinct observations with distinct denominators. Refused source/protocol outcomes remain observations; an infrastructure or integrity fault prevents complete-study certification. The [execution integration](../../src/python/puf_snn/experiments/shared_noise_final_execution_v1.py) and [Authentication-v2 specification](../authentication-v2-protocol-spec.md) preserve those boundaries. Recording consumers exercise release behavior: they invoke neither trained SNN inference nor a physical Quest PUF.

## Evidence persistence and credential custody
Canonical plan/attempt identities bind phase, device, enrollment, condition, trial, policy and execution position. A permanent execution claim prevents reentry. Every attempt follows **start-before-work** and **evidence-before-completion** ordering. Journals contain at most 512 attempts per segment; descriptors bind global offsets and the previous segment receipt, while journal transition indices are local to their segment. Complete scientific coverage remains global.

The [persistence layer](../../src/python/puf_snn/experiments/shared_noise_final_persistence_v1.py) retains protected synthetic manufacturing/enrollment inputs, helper and credential material, independent-verifier material, original invocation/retrieval results and protocol evidence in closed SHA-256/HMAC envelopes. Replay reads the original T result rather than performing another retrieval. Public reports omit credentials and keys; session keys are not retained. This protected synthetic store supports regeneration, not a claim of hardware secret protection or encryption.

Source snapshots retain exact file bytes, configuration/schema identities, actual imported project origins and recorded interpreter/dependency artifacts. Full boundary checks rehash source/runtime; per-attempt checks retain file metadata/import identities without repeatedly hashing the entire source set. Missing/changed evidence, unresolved starts, pending publications, faults and uncertain termination remain diagnostic evidence, never silently repaired or omitted. Hashes and protected anchors make conflicting histories detectable; they cannot reconstruct lost work.

The proposed `shared-noise-final-trusted-researcher-v2-proposed` adapter uses one verified real researcher SID, safe disjoint paths, ordinary single-link files and exact source/runtime checks. Separate custody, anchor and receipt keys bind records against accidental inconsistency; they do not defend against the trusted user. Separate retention/replay processes provide computational separation, not independent administrative custody. The original RSA/DACL/SID policy remains under its original version.

## Incremental checkpoint optimization
Repeated full-prefix inspection revisits increasingly large historical populations. For N=108,000 and K=512, 211 segments produce **11,451,360 checkpoint attempt visits per observer** under the original strategy. The implemented incremental strategy independently checks each new segment and retains verified heads/manifests in writer and retainer contexts. One live retention process opens its index once, independently observes proposals and authenticates predecessor-linked anchors. Context loss or poisoning stops execution; no context restoration/resume exists.

Both observers still comprehensively inspect the entire population at terminal. The projected coverage is **215,520 visits per observer**: 107,520 before the final boundary plus 108,000 at terminal. This is approximately **98.12% less checkpoint coverage**, or **53.13 times fewer visits**. It is not a measured 53.13-fold runtime improvement: individual validation paths reread records, source checks remain, and replay/acceptance still inspect complete evidence.

The policy identifier is `incremental-segments-terminal-full-v1-proposed`. Corruption introduced into previously retained historical evidence may first be detected at terminal verification or reconciliation, rather than the next checkpoint. New-segment/predecessor/namespace faults retain their checkpoint boundaries. Comprehensive terminal observation, both full reconciliation passes and current-evidence acceptance remain mandatory. This changed detection timing needs explicit researcher/technical disposition; implementation and nonfinal qualification do not formally adopt the policy.

## Reproducibility and reconciliation
The [planner](../../src/python/puf_snn/experiments/shared_noise_final_plan_v1.py) preserves separate final manufacturing/enrollment, measurement, scheduling and bootstrap domains, disjoint from calibration. S/M reading-zero matching and the complete common-control noise alias are explicit. Different rho cells share device/trial pairing, not identical noise realizations. Scientific replay regenerates the noiseless reference/helper, indexed readings, vote and BCH result; OS-random protocol bytes and timings are inspected as retained observations rather than regenerated.

Two fresh read-only reconciliation processes publish authenticated receipts outside scientific evidence. Acceptance requires different process identities and exact agreement of complete populations, source-record digests, observations, work counts, device summaries and anchor head, then compares them with current evidence. Replay supplies no new samples and performs no replacement stored lookup or new handshake. [Receipt contracts](../../src/python/puf_snn/experiments/shared_noise_final_contracts_v1.py) distinguish these facts from a caller-provided success flag.

Saved qualification-007 populations exactly match the earlier full-prefix qualification-003 populations at both 18 and 180 attempts. Static receipt authentication and full-row comparison support fixture-level equivalence despite different source snapshots, journals and fresh protocol material. They do not establish final-scale equivalence or independent administrative custody.

## Researcher-controlled Windows qualification
The retained `researcher-windows-qualification-007` evidence is the current researcher-controlled nonfinal qualification record. Its `terminal.txt` and `guarded-regressions.txt` record **628 guarded tests in 242.188 seconds: 626 passed, two expected platform skips, zero failures/errors**. The skips concern symlink-creation availability and POSIX directory-fsync semantics. Earlier overlapping suite totals are not additional independent validation.

The two demonstrations retained the following results in `windows-summary.json`, their separate supervision reports and `nonfinal-acceptance.json`:

| Quantity | 18-attempt demonstration | 180-attempt demonstration |
|---|---:|---:|
| Supervised elapsed time | **44.250 s** | **99.515 s** |
| Completed attempts / matched blocks / devices | 18 / 6 / 1 | 180 / 60 / 1 |
| Runtime PUF readings | 24 | 240 |
| Majority-3 votes | 6 | 60 |
| Runtime reconstructions / BCH decodes | 12 / 12 | 120 / 120 |
| Stored retrievals | 6 | 60 |
| Journal events / sealed segments / checkpoints | 36 / 2 / 3 | 360 / 3 / 4 |
| Each replay: readings / trial decodes | 24 / 12 | 240 / 120 |
| Each replay: reference / helper / enrollment-check decode | 1 / 1 / 1 | 1 / 1 / 1 |

Each run has two agreeing reconciliation processes and one consistent live retainer across all its checkpoints. Both supervisors returned success with no first fault; both acceptances state `accepted_nonfinal=true`, `final_analysis_eligible=false` and zero reserved scientific attempts/bootstrap draws. The writer-inclusive complete paths were 42.4381671 and 96.2476821 seconds, respectively; these differ from enclosing supervision time.

Historical corrections addressed subprocess import bootstrapping, the Windows venv redirector/PID gate, supervisor control-directory ordering, retention imports occurring after source-boundary capture, and loss of host-floor diagnostic detail. Source guards and memory floors were preserved. The locally archived `supervisor-180-attempt-correction-2026-12-06.txt` documents the last investigation: the earlier host-floor attribution is an inference from retained control state/source ordering, not a recovered traceback or failing memory sample. Subsequent duplicate execution requests were reported refused, as required by exclusive existing-root/control checks; they do not invalidate the original accepted 180 run. Separate duplicate-refusal diagnostics were not found in the inspected original transcript/control evidence, so no count or exception payload is inferred.

Qualification-007 remains preserved under source identity `bb4622e193848f350a87f90403524521577cc187defa6e58af3efade2f73c0c0`. At entry, its 62 source members differed only in the Week 11 specification; all seven runtime artifacts matched. Closeout changes four operational members (contracts, final access adapter, final CLI and supervisor) plus that document. No scientific implementation, configuration, seed declaration, statistical algorithm or dependency artifact changed. Exact raw comparisons are retained in `tmp/final-operational-closeout/qualification-applicability.json`.

The v2 policy replaces external RSA authority and separate Windows accounts with explicitly selected, named/dated researcher integrity records and accepted hash-bound gate records. Separate preparation and execution decisions remain single use. `draft-release` creates only unsigned identities and local random integrity keys; the manual terminal recorder requires the researcher to review and confirm the actual decision. It never records faculty acceptance itself. Saved calibration receipt/acknowledgment bindings are checked without rerunning calibration. Source/config/runtime, host/output, prepared artifacts and all 14 gate records remain bound.

The v2 supervisor obtains a real process handle before work, acknowledges observation, and requires exit code zero before publishing an exit record. Subsequent replays/acceptance require these records. A done file is insufficient. The original policy is retained unchanged except for shared safe-input checks; it is not silently reinterpreted.

All 22 focused contract/wiring tests passed under reserved-stream guards (zero failures/errors/skips). The accepted actual-process 18 fixture has five zero exits and exactly matches qualification-007 population; operator-stop and nonzero-exit-after-done checks passed. Targeted closeout results and the independent agent review are retained in `tmp/final-operational-closeout/`. These supplement applicability of qualification-007; they do not relabel its source identity or repeat its broad sequence. The actual-process fixture uses existing nonfinal identities and unchanged fixture allocation validators, with reserved-stream guards. There is no fixture escape in final roles. Consult the execution reference for exact results and remaining launch gates.


## Computational resource characterization
Desktop profiling, bounded demonstrations and full-size artificial schedule/envelope characterization provide complementary evidence. The latest basis is qualification-007's saved `resource-scenario.json` and `complete-envelopes.json`, retained locally rather than linked as clone-accessible documentation. The earlier [resource data](final-resource-assessment-data-2026-12-04.json) and [complete-contract development data](final-execution-candidate-resource-data-2026-12-05.json) retain the preceding measurements and derivations.

| Quantity | Current basis and interpretation |
|---|---|
| Full-study elapsed estimate | **16.64 h unpadded; 33.27 h doubled**, extrapolated from the accepted incremental fixture, not measured final duration. |
| Evidence files | Approximately **650,000**, including 648,000 core per-attempt files plus segment/source/control material; no full-size throughput benchmark. |
| Storage | **4–6 GiB logical**, **6–8 GiB rounded file data**, plus a **separate 2 GiB filesystem metadata allowance**. Logical and rounded figures describe the same data and are not additive. |
| Complete artificial metadata | **214,251,064 bytes**; includes full schedule and enclosing contract. |
| Complete artificial reconciliation receipt | **108,133,910 bytes**; includes the population and enclosing authenticated/reporting fields. |
| Artificial-envelope peak process commit | **1,971,077,120 bytes**, with generic index/numerical baseline and overlapping parse/buffer graphs live; not a final-run memory upper bound. |

The estimator separates fixture checkpoint/retention time from remaining complete-path work, scales the latter by 600 and the former by checkpoint coverage, then applies 2× headroom. Both replay transports are already included; adding them again double-counts work. Four-KiB rounding excludes NTFS metadata; API file-data measurements and whole-volume free-space changes are not total physical allocation.

Process-local `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1` limits are retained for every role. The archived December 6 import probes measured **1,390,317,568 bytes** private commit under default settings versus **108,322,816 bytes** with these settings, with corresponding available-commit improvement. These were bounded import observations, not a controlled final-study memory comparison or reconstruction-outcome measurement.

The historical 36-hour allowance is retired for the proposed release. Reserve **48 hours for the supervised study**, with a 44-hour sum of phase ceilings and 4 hours total-clock contingency. Preparation/review and verified backup have separate <=2-hour windows; faculty/prepared-artifact review time is outside the scientific clock. The 33.27-hour doubled estimate already includes checkpoint retention/terminal verification and both replay transports, so these are not added again. This is a planning reservation, not a measured upper bound. The full proposed limits and current admission observation are in the [execution reference](final-experiment-execution.md#computational-resource-requirements).

## Limitations and implementation status
Results remain conditional on simulated manufacturing/noise, noiseless enrollment and a 32-bit pilot credential. There are no final cohort observations, final correlation estimates, physical PUF measurements or trained-SNN inference results. Full-scale filesystem throughput, cross-device BCH-cache growth and complete final replay/reporting transients remain unmeasured. File synchronization/process-death evidence does not establish physical power-loss or NTFS directory-entry persistence. The proposed trusted-user model does not claim administrative independence. Scientific/policy acceptance, launch admission, prepared-artifact review and final release remain outstanding.

Task 14 regenerated reserved scheduling/common-offset planning metadata through inherited tests; exact partial draw counts are unknown. Its separate disposition remains open. The development report records no reserved scientific acquisition, manufacturing, enrollment, credential or bootstrap work.

The experiment is a proposed frozen candidate awaiting faculty review, with completed calibration acknowledgment and outstanding scientific/reporting decisions and technical release requirements. The [execution reference](final-experiment-execution.md) consolidates those requirements and the current manual interfaces; it does not issue scientific acceptance or execution authority.