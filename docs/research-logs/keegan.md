# Keegan Hoyne's Research Log

**Owner:** Keegan Hoyne  
**Current week:** Week 7

**Last updated:** October 12, 2026

## Current research question

What does simulated-PUF credential reconstruction contribute beyond a provisioned credential under the same authenticated session/window policies, and can the frozen motion-plus-anomaly pipeline meet the stated reliability, inference-release and complete-processing latency targets?

## My part of the project

I'm responsible for
- Quest 3 head-motion logging
- The synthetic data generator
- Data validation and leakage tests
- Dataset splits
- Logistic regression and random forest
- SNN motion classification
- Sensor abnormality detection
- Model and latency evaluation

Will is responsible for
- The simulated PUF
- PUF measurements
- Credential reconstruction
- Session authentication
- Protecting and verifying each window
- Authentication attacks and results

We share the window format, threat model, integration, research question, literature review, presentation, and final evaluation.

## Project summary

The project tests a software system that protects Quest 3 head-motion windows before they reach a classifier.

A simulated noisy PUF helps reconstruct credential material for session establishment. HMAC checks each protected window's integrity and knowledge of the session key. Separate verifier-side state checks session identifiers, freshness, duplicates, and sequence order.

Accepted windows go to a motion classifier. A separate abnormality detector checks for unusual sensor patterns.

We'll use the same data, splits, attacks, and timing methods when comparing the different system versions.

The independent credential-verification key and admission authorization remain separate trust dependencies; the simulated PUF is not the only source of trust. The 32-bit pilot credential is a proof-of-mechanism choice, not a production-strength secret. Modified/replayed-window rejection primarily follows from message authentication and verifier state. A matched provisioned-credential control is still needed to isolate the PUF component's additional role and admission cost.

## Current conclusion and reporting boundary

The evaluated software prototype enforces the tested authentication and inference-release policies and offers improved nominal reconstruction reliability, but its original/default complete motion-plus-anomaly processing paths do not meet the provisional 20 ms p95 target.

The reliability improvement belongs to Will's standalone reconstruction comparison, not an integrated majority-3 v2 result. Original recurring p95 values are 27.76 ms for logistic motion/logistic anomaly, 30.30 ms for logistic motion/forest anomaly and approximately 50-54 ms for SNN-32/forest anomaly. Fresh-session setup is separate and adds startup/recovery cost. The two-second motion acquisition window is additional; physical acquisition, network transmission and durable audit storage are excluded from post-window processing times.

Only the separate opt-in exact-quality candidate's logistic/logistic recurring path meets the numerical 20 ms target in both bounded comparison blocks; its fresh path and the forest-anomaly paths still miss. Neither SNN outperforms the conventional baselines. Frozen anomaly thresholds still miss the 90% medium/high recall target, and logistic also exceeds the 5% clean-FPR criterion. Small legitimate nods becoming ambiguous with still are not automatically abnormal sensor corruption.

Current evidence and unresolved decisions are consolidated in [the Week 7 study status](../week7/study-status.md) and [release status](../week7/release-status.md), published at `509a0ce6e54f2567300b4ac00de80158946e6eaa`. Earlier weekly sections retain their historical timing boundaries and then-outstanding tasks; they are not current claims of complete-path target attainment. No real Quest/human-data validation, production-security proof or complete shared release is claimed.

---

# Week 1: Initial Research and Planning

## Week 1 summary

During Week 1, I
- Helped narrow the project
- Selected head motion as the first sensing task
- Defined the 5 motion classes
- Planned the Quest data format and trial process
- Separated authentication, classification, and abnormality detection
- Reviewed the assigned research papers
- Planned the attacks and evaluation
- Helped divide responsibilities
- Created most of the first presentation
- Wrote the 1 page research spec

The biggest lesson was that authentication and abnormality detection solve different problems.
A replayed valid window may look normal to the SNN, but authentication should reject it as old or duplicated.
A correctly authenticated window may still contain unusual sensor behavior if the data was changed before it received a valid tag.

## Project scope decisions

We selected these motion classes
- nod
- shake
- look_left_return
- look_right_return
- still

We chose head motion before hand tracking because it gives us a smaller first problem.
The first action window lasts 2 seconds and targets 120 samples at 60 Hz.

A trial contains
1. A 1 second prompt
2. A 2 second action
3. A 1 second rest

still means no intentional movement during the 2 second action window. It isn't the same as the rest period.

## Data plan

The first window format includes
- Head position
- Quaternion orientation
- Capture timestamps
- Tracking-valid status
- Device ID
- Session ID
- Trial ID
- Window ID
- Sequence number
- Motion label

I also identified data leakage as a major risk.
We won't randomly place pieces of one trial into training and testing. Complete trials and sessions must stay in one split.

## Model plan

The model order is
1. Logistic regression
2. Random forest
3. SNN classifier
4. Separate abnormality detector

LightGBM may be added after logistic regression and random forest work.

The SNN won't handle authentication keys or tags. It only processes windows that pass the authentication gate.

## Attack plan

Authentication should handle
- Same session replay
- Prior session replay
- Cross device substitution
- Cross session substitution
- Payload changes after tagging
- Protected metadata changes
- Duplicates
- Stale or reordered windows

The abnormality detector should evaluate
- Noise
- Drift
- Timestamp jitter
- Dropped samples
- Frozen poses
- Sudden pose jumps

## Evaluation plan

We plan to compare
1. Conventional classifier without authentication
2. SNN without authentication
3. Authenticated data with a conventional classifier
4. Authenticated data with an SNN

Planned measurements include
- Accuracy
- Precision and recall for each class
- F1 for ecah class
- Macro-F1
- Confusion matrices
- Attack rejection
- Authentication false accepts and false rejects
- Abnormality false positives
- Authentication latency
- Inference latency
- Total post-window latency

## Literature reviewed

| Source | Main lesson | How it affected the project |
|---|---|---|
| Nair et al., 2023 | VR motion can help identify users. | We treat motion as sensitive data and use pseudonymous IDs. |
| Cha et al., 2026 | PUF-derived keys can support XR authentication. | It gives us the closest authentication reference, but our PUF must be labeled simulated. |
| Eshraghian et al., 2023 | LIF SNNs can be trained with surrogate gradients. | It supports the first snnTorch classifier plan. |
| Rafique and Cheung, 2020 | VR tracking can be blocked or changed. | It supports testing freezes, noise, missing data, and jumps. |
| Shoaib et al., 2025 | XR attacks can be studied with detailed logs. | We'll record the attack, decision, reason, and latency. |
| Bäßler et al., 2022 | SNNs can detect unusual time-series patterns. | It supports testing a separate abnormality detector. |
| Li et al., 2023 | SNNs can classify temporal human activity. | It supports using head motion as the first classification task. |
| Sharmin et al., 2019 | SNNs can still be affected by adversarial inputs. | We won't assume the SNN is automatically robust. |

## Week 1 deliverables

- First research specification
- First presentation
- Research question
- Threat model
- Quest sensing and data plan
- Attack plan
- Evaluation plan
- Literature tables
- Tool plan
- Responsibility split
- First month plan
- Works cited
- Initial repository layout

## Feedback received

Dr. Garcia said the direction was much stronger, but it was still a plan instead of an implementation ready specification.

The main requested changes were
- Use measurable targets
- Clearly say the PUF is simulated
- Make the research gap statement more careful
- Define the Quest data process in detail
- Test leakage with code
- Simplify the first PUF design
- Train conventional models before the SNN
- Define abnormality detection separately
- Reduce the number of first-month attacks
- Keep a cumulative research log
- Produce working code and results

---

# Week 2: Revisions and First Implementation

## Week 2 summary so far

I've
- Read Dr. Garcia's full feedback
- Updated the research question
- Replaced vague goals with starting numerical targets
- Made the data and split rules more exact
- Defined the first abnormality experiment
- Prepared the pilot configuration and schemas
- Prepared the synthetic generator
- Prepared the validator
- Prepared the first data and leakage tests
- Reorganized the repository
- Updated the research plan and literature matrix

The original synthetic-data run produced 1,800 windows, passed the standalone validator, and passed 5 automated tests. After the Week 2 presentation, Dr. Garcia requested expanded evidence and documentation. I completed the expanded run on September 15: the saved dataset matched fixed-seed regeneration, all 21 expanded tests passed, and the analysis produced the requested tables, figures, sample window, environment record, and split-overlap evidence.

## Main Week 2 changes

| Feedback | Change |
|---|---|
| The success criteria were vague | Added starting targets for rejection, false rejects, macro-F1 change, and latency |
| The slides implied a physical Quest PUF | Changed the project to a software prototype using a simulated noisy PUF |
| The research gap was too absolute | Changed it to “based on our targeted review so far” |
| The data plan needed more detail | Added the Unity inputs, coordinate frame, quaternion rules, resampling, and validity rules |
| Leakage needed to be tested | Added trial and session leakage checks |
| The PUF design was too complicated | Removed unsupported PUF and error-correction choices |
| The SNN came too early | Put logistic regression and random forest first |
| The abnormality target was unclear | Defined a separate clean-versus-changed experiment |
| The attack list was too large | Split attacks into required and later tiers |
| Faculty wanted working evidence | Prepared the generator, validator, and tests |

## Current data choices

The synthetic pilot uses
- 6 synthetic device groups
- 3 sessions per device
- 20 trials per class in each session
- 5 motion classes
- 120 samples per window
- 1,800 total windows
- Random seed 7

The split is
- Session 1 for training
- Session 2 for validation
- Session 3 for testing

The 1,800 windows should be divided into
- 600 training windows
- 600 validation windows
- 600 testing windows
- 360 windows for each motion class

These counts were observed in the original run. The windows aren't claimed to be statistically independent, and the device groups don't model stable physical-headset differences.

## Current validation rules

The validator checks
- Required fields
- 120 samples per window
- Sample order
- Increasing timestamps
- No timestamp gap above 50 ms
- Normalized quaternions
- Quaternion sign continuity
- At least 95% valid tracking
- Positive window duration
- Unique window IDs
- Correct sequence numbers
- One split per session
- No source-trial leakage

## Current abnormality definition

A normal example is an untouched clean window.
A suspicious example is a clean window changed by one documented Tier-2 transform before authentication.
The first detector will be supervised because the synthetic program gives us the correct label.
The first models will be logistic regression and random forest. A separate SNN abnormality model comes later.

## Expanded Week 2 evidence run

I ran these commands from the official repository

python -m pip install -e .
python src/python/scripts/generate_data.py
python src/python/scripts/validate_data.py
python src/python/scripts/analyze_synthetic_data.py --run-tests --machine-model "HP Pavilion Plus Laptop 16-ab1xxx"

The run recorded
- 1,800 windows and 216,000 samples
- 600 windows in each split and 360 windows in each class
- 20 windows per class in every device-session group
- 0 missing saved sample slots, extra samples, invalid tracking flags, rejected windows, validation errors, and resampling events
- 0 prohibited window, source-trial, trial, or complete-session ID overlaps
- the expected overlap of the same 6 synthetic device/profile IDs across the cross-session splits
- an exact match between the saved dataset and regeneration with seed 7
- 21 passed tests, 0 failures, 0 errors, and 0 skipped tests in 10.381 seconds

The analysis also produced a complete sample window, a human-readable evidence report, a machine-readable evidence record, representative class trajectories, and a device/session comparison.

## Current environment

- Computer: Windows laptop
- Machine model: HP Pavilion Plus Laptop 16-ab1xxx
- Pilot configuration: `configs/pilot.json`
- Window schema: `schemas/quest-window.schema.json`
- Generator seed: 7
- Planned model seeds: 7, 17, and 27
- Original Week 2 Python version: 3.12.7 through an MSYS-based virtual environment
- Expanded evidence Python version: 3.13.14 in the Windows virtual environment
- Unity and OpenXR versions: waiting for lab confirmation

## Current blockers

| Item | What I'll check | What faculty or the lab must confirm |
|---|---|---|
| Quest setup | Headset inventory, developer mode, ADB, and existing setup | Which devices we can use and who controls access |
| Computer setup | Unity, Android, OpenXR, Python, and Git requirements | Which computer is approved for deployment |
| Human data | Keep current work synthetic | Which pre-clearance tests and recordings are allowed |
| Latency | Report median and p95 by stage | Whether the starting targets are appropriate |
| Data storage | Draft storage and deletion rules | Which approved service and policy to use |
| Main split | Explain the limits of each split | Whether cross-session should be the main pilot claim |
| FPGA work | Define the required software results first | Whether and when hardware work should begin |

### September 8, 2026 — Synthetic data testing

**Completed:** I ran the scripted head motion generator, standalone validator, and automated tests.

**Artifact produced:** The generator created 1,800 synthetic windows using schema v0.2. I recorded the results in `results/week-2/keegan/keegan.md`.

**Evidence:** The dataset contained 600 windows in each split and 360 windows for each motion class. All 5 automated tests passed. The tests checked valid data, repeatable generation, class balance, quaternion validation, session leakage, and source-trial leakage.

**What I learned:** The current generator and validation pipeline work together correctly. The split tests also showed that the validator can catch the two main leakage mistakes included in the current test suite.

**Current limitation:** These results only validate synthetic data and the rules currently implemented in the code. They do not prove that the data matches real Quest 3 motion or that it supports accurate classification.

**Next step:** Review a few generated records, confirm the shared sensor window interface with Will, and prepare the same schema for the Quest logger.

### September 15, 2026 — Expanded Week 2 evidence

**Completed:** I reran the generator and validator, then ran the expanded data and split test suite through `analyze_synthetic_data.py` using the machine model `HP Pavilion Plus Laptop 16-ab1xxx`.

**Provenance:** The run used repository commit `3936cc60377368dead0bbfa692df113cb41c7798` with a clean working tree. The generated dataset SHA-256 was `0e29a1091db2a82968e75ef879934cb3164c38f4df874766f2c29c76b3231f00`.

**Results:** The saved dataset exactly matched regeneration with seed 7. It contained 1,800 windows, 216,000 samples, 600 windows per split, and 360 windows per class. All 21 tests passed in 10.381 seconds with no failures, errors, or skipped tests. The analysis found no missing saved sample slots, extra samples, invalid tracking flags, rejected windows, dataset validation errors, or resampling events.

**Split evidence:** Window IDs, source-trial IDs, trial IDs, and complete session IDs had zero overlap between every split pair. The same 6 synthetic device/profile IDs intentionally appeared in all three splits because the experiment is cross-session rather than cross-device. No human participant data was used.

**Artifacts:** The analysis created `keegan-evidence.md`, `keegan-evidence.json`, `representative-trajectories.png`, `device-session-variability.png`, and `data/examples/sample-window.json`.

**Interpretation:** The results provide inspectable evidence that the generator, schema, validator, and split checks work together at the recorded commit. The plots also show the current limitation: orientation templates overlap across device and session groups, and the small position differences come from trial noise instead of calibrated device or session effects. This does not establish physical realism or real Quest performance.

### Shared tasks

- Agree on the exact authenticated-window format.
- Define the first 5 Tier-1 tests.
- Finish the faculty decision memo.
- Update both research logs.
- Prepare the revised presentation.

## Week 2 feedback received after the presentation

Dr. Garcia said the project framing and separation of responsibilities were much stronger. She also said the weekly report needs inspectable, reproducible evidence rather than statements that an artifact or test exists.

For my Week 2 synthetic-data work, the required additions are
- repository URL and relevant source commit
- exact recreation commands in the README
- the complete generator configuration and seed
- schema field descriptions, types, units, valid ranges, and a sample window
- exact motion-generation settings and limitations
- class counts by device and session
- missing-data, tracking, rejection, fixed-grid/resampling, and quality counts
- each test's purpose, expected result, and actual result
- identifier lists and prohibited-overlap checks for every split
- representative class trajectories and device/session variability figures
- an explanation that device groups don't provide class information or model physical devices

She also clarified that the primary split is cross-session, not cross-device or cross-person, and that personal-computer timing must include the machine and software context.

## Week 3 conventional classifier update

I implemented logistic regression and random forest using 840 relative-position and relative-quaternion features per window. Labels, identifiers, timestamps, tracking flags, and other metadata are excluded from the classifier input. Session 1 is training, session 2 is validation, and session 3 is testing.

The first Week 3 run reported 1.0000 for both models. I did not treat that as a real performance claim. The baseline audit found 480 exact orientation trajectories shared between test and training windows; orientation-only and combined features therefore reached 1.0000 on the original fixed-template data. Position-only accuracy was lower at 0.6167 for logistic regression and 0.5967 for random forest.

I corrected the generator by adding deterministic per-trial variation to position, orientation, timing, noise, drift, and still-motion behavior. The regenerated 1,800-window dataset still has 600 windows per split and 360 windows per class. The corrected diagnostic found zero exact test-to-training orientation matches, zero exact combined-feature matches, and zero near-duplicate orientation pairs under the 1e-6 tolerance. All 28 Python tests passed, the generated data passed validation, and the run used generator seed 7 with model seeds 7, 17, 27, 37, and 47.

| Model | Validation macro-F1 | Test accuracy | Test macro-F1 | p95 preprocessing + inference |
|---|---:|---:|---:|---:|
| Logistic regression | 0.8825 +/- 0.0000 | 0.9017 +/- 0.0000 | 0.9032 +/- 0.0000 | 0.9447 +/- 0.1519 ms |
| Random forest | 0.8607 +/- 0.0024 | 0.8933 +/- 0.0033 | 0.8936 +/- 0.0033 | 14.1448 +/- 1.4158 ms |

The values are means +/- sample standard deviations across model seeds. The corrected ablations gave 0.3533/0.3250 position-only accuracy, 0.8733/0.9000 orientation-only accuracy, near-chance permuted-label accuracy, and 0.1900 safe-metadata-only accuracy for logistic regression/random forest. Identifier-only accuracy remained 1.0000 because synthetic identifiers contain class names; identifiers remain excluded from the real feature matrix.

The timing measurements use 20 warm-up predictions, 600 individual one-window predictions, and `time.perf_counter_ns()`. Both measured preprocessing-plus-inference p95 values are below the provisional 20 ms classifier-stage target. They do not include authentication, abnormality detection, or the rest of the authenticated system.

The Quest logger correction also completed: the Unity EditMode suite now has all 9 tests passing in 0.043 seconds. The tests cover queued artificial-stream processing, fixed-grid interpolation, quaternion normalization and sign continuity, zero-orientation rejection, timestamp-gap rejection, tracking thresholds including exactly 114 valid samples out of 120, and JSONL writer validation. No human-derived motion data was collected.

Recorded baseline environment: HP Pavilion Plus Laptop 16-ab1xxx, Windows 11, Intel64 Family 6 Model 170 processor, CPython 3.13.14, NumPy 2.5.3, scikit-learn 1.9.1, and Matplotlib 3.11.2.
Repository: https://github.com/Keellonn/PUF-SNN  
Corrected implementation and results commit: `e4e0523d9232ded6c7ff266fd5d495a8c8d31fc0`
Base commit reported by the corrected diagnostic: `2c11de84bf4e321e81ce34d88dd371a25e7d8cc6`  
Corrected pilot configuration SHA-256: `7e9b12fa8679c9fe08e9396b1a9ea0f3c36465afce07f666c6d5817021924846`  
Corrected dataset SHA-256: `752b009588f3e721a8bf2f8f8fcd1cdf0f7e998446b60953dd34dd5e9e54d661`  
Original audited dataset SHA-256: `0e29a1091db2a82968e75ef879934cb3164c38f4df874766f2c29c76b3231f00`  
Working tree status during the corrected run: not clean because the fixes had not been committed yet

# Week 4: Authenticated Window Integration

## Shared interface and ownership agreement

I confirmed the authenticated-window contract with Will before continuing the integration work. We agreed that HMAC-SHA-256 covers the complete canonical `protected` object, motion values use fixed eight-decimal strings, and the tag remains in a separate `authentication` object. I am responsible for converting validated Quest windows into the protected motion payload and ensuring that rejected verifier decisions cannot reach inference. Will is responsible for PUF credential reconstruction, session-key derivation, tag verification, verifier-owned replay and sequence state, and the authentication attack measurements.

The protected object now includes the protocol and schema versions, device, session, and window identifiers, sequence number, capture bounds, data-quality summary, and all 120 processed motion samples. Labels, dataset splits, predictions, and verifier audit decisions remain outside the trusted sender message.

## Cross-language representation and inference gate

I implemented the Python authenticated-window builder, deterministic canonical serializer, strict JSON schema, test-only golden-vector generator, and authentication-to-inference gate. The canonicalization rules use sorted compact UTF-8 JSON, exactly eight decimal places for position and quaternion values, round-half-even behavior, normalized negative zero, integer timestamps and quality counts, and rejection of nonfinite values.

I also implemented the Unity canonical writer. Python and Unity produced the same SHA-256 value for the shared artificial motion window. The saved canonical object contains 24,308 bytes and has SHA-256 `87c89fca1426ed031788192fbcee551e91036f5d72301da4a7d5137f63bfdf2d`. The public test-only key produced expected HMAC-SHA-256 `b8ae3c52deefcb0432334388671bf82f8fec41b1a2f7edb016f5012301a882e1`.

The final targeted evidence had all 8 authenticated-window and golden-vector Python tests pass in 0.025 seconds, all 4 inference-gate tests pass in 0.013 seconds, and all 13 Unity EditMode tests pass. The Unity total includes the original nine logger tests and four new tests for the 95 percent boundary, Python golden hash, nonfinite-value rejection, and protected-motion mutation.

The inference gate requires an accepted verifier result to match the device, session, window, and sequence number in the protected message. A rejected or mismatched result stops before feature processing or inference. The accepted-path test also confirms that the fixed-decimal transport representation preserves the conventional-classifier feature vector.

Repository: https://github.com/Keellonn/PUF-SNN  
Authenticated-window interface commit: `e1c4bf4775e1b4c63657167f46edc5d6e7e72cee`  
Cross-language serialization, inference-gate, tests, and evidence commit: `9bb890c84a23dfef2ecf087292e5d772328c92c5`

## Original next modeling step (historical)

1. Connect the verifier implementation and derived test session key to the agreed authenticated-window interface.
2. Run and document the five Tier-1 authentication attacks with exact expected and observed rejection reasons.
3. Measure authentication latency and total post-window latency using the stable integrated path.
4. Begin the SNN baseline after the Tier-1 integration path is reproducible and its current limitations are documented.
5. Continue Quest logger work without collecting or retaining human-derived motion data unless an approved later phase changes that scope.

## Week 4 feedback evaluation

The original template-leakage finding and Week 4 baseline remain preserved in this log. This follow-up uses the same corrected dataset, separate model-initialization/training seeds, and explicitly scoped diagnostics rather than overwriting that run.

| Model | Test macro-F1 mean | SD |
|---|---:|---:|
| logistic_regression | 0.9032 | 0.0000 |
| random_forest | 0.8936 | 0.0033 |
| SNN 64, separate training seeds | 0.8500 | 0.0167 |
| SNN 32, architecture ablation | 0.8619 | 0.0051 |

The 64-neuron follow-up has mean test accuracy 0.8494. Its macro-F1 gap to the strongest conventional model is 5.32 percentage points; the provisional five-point target is not met. Conventional SD uses the original diagnostic's sample-SD convention; SNN SD uses its saved population-SD convention. Neither estimates variation across independent human/device datasets.

Full-window cross-split duplicate check: True. All three split-pair counts and physical before/after nearest-neighbor distributions are in data-diagnostics.json; provisional sensitivity thresholds are not a universal no-leakage proof.

The saved reports contain per-seed/pooled precision, recall, F1, support and complete confusion matrices, training loss/validation-F1 curves and best/stopping epochs. Pooled predictions reuse the same source test windows. LR's deterministic lbfgs procedure explains unchanged fixed-data results across model seeds.

The predefined 32-versus-64 comparison selected 32 neurons using validation macro-F1 only. The 32-neuron ablation has mean test accuracy 0.8611, mean macro-F1 0.8619 and a 4.12-point gap to the strongest conventional model, so the provisional five-point criterion is met. It has 1,445 trainable parameters versus 4,933 for the reference model. The existing 64-neuron baseline remains the reference; Session-3 comparison did not drive another tuning loop.

Nod/still trajectories, per-window motion statistics, intentional-amplitude/duration sweep, moderate paired stress tests and conventional feature ablations are recorded in motion-analysis. Initial-orientation changes are relative-pose invariance checks; low-amplitude nominal nod labels become ambiguous near still. Synthetic success does not establish realistic physical motion.

Pipeline timing compares the same binary32-quantized motion through classifier-only and authenticated paths. Accepted predictions must match; the bad-tag timing path makes zero preprocessing/classifier calls and preserves sequence state. Total time is measured directly. Loading, capture, networking and durable audit I/O are excluded. Session setup uses a known-correct synthetic candidate, so reconstruction reliability and overall legitimate-window availability are not established.

Conclusion: The follow-up misses the provisional accuracy-gap target; do not describe this new run as meeting the competitive-baseline criterion. These are CPU software-prototype results, with no measured energy advantage, physical Quest result, cross-person or cross-device classifier generalization.

### Post-window pipeline timing

| Model | Path | Median range (ms) | p95 range (ms) | Largest observed time (ms) |
|---|---|---:|---:|---:|
| Logistic regression | Classifier-only pipeline | 1.741-1.934 | 2.145-2.495 | 3.697 |
| Logistic regression | Authentication plus classifier | 9.063-9.207 | 10.894-11.099 | 354.627 |
| SNN 64 | Classifier-only pipeline | 8.817-9.182 | 9.581-10.315 | 16.012 |
| SNN 64 | Authentication plus classifier | 15.824-17.295 | 18.324-18.737 | 335.650 |
| Random forest | Classifier-only pipeline | 13.057-14.254 | 15.402-15.986 | 22.718 |
| Random forest | Authentication plus classifier | 20.519-20.974 | 23.831-24.234 | 387.297 |

Ranges describe separate seed runs, not pooled percentiles. Each condition used 20 warm-up and 600 timed windows per seed with time.perf_counter_ns. The SNN pipeline comparison uses 64 neurons, not the 32-neuron ablation.

Bad-tag receiver timing: median 0.9164 ms, p95 0.9814 ms, maximum 1.3537 ms over 600 repetitions, with zero classifier calls and unchanged sequence state. These timing repetitions are not independent Tier-1 security trials.

Authenticated LR and SNN p95 values were below 20 ms; authenticated RF p95 was above 20 ms. Maximum accepted times exceeded 20 ms in every authenticated condition. Slow observations were inside the adapter timer, but their cause is not established. These measurements do not provide a real-time deadline guarantee.

Classifier-only pipeline timing includes the common binary32 conversion, adapter/preprocessing, normalization where applicable, tensor handling and output decoding. Authentication paths also include actual verifier and in-memory audit work. PUF reconstruction, independent credential verification, session setup, capture, loading, networking and durable audit I/O are excluded. Nested stage percentiles must not be summed to estimate total time.

### Final software validation

- Saved full Python suite: 322 tests passed. The 74 targeted revision tests are included in this total.
- Reviewed Unity screenshot: 15 of 15 EditMode tests passed, comprising 9 logger, 4 legacy canonical-writer and 2 final binary-writer tests.
- Dataset validation: 1,800 windows, balanced across the five labels and three splits.
- Supplemental .NET positive checks: 11 scalar groups and 26 complete-window vectors. This evidence is separate from actual Unity execution.
- Five C# negative vectors were rejected with zero classifier calls, unchanged sequence state and subsequent valid-window acceptance.
- The detailed SNN report has a reporting-only conclusion amendment recorded in its manifest. Training, checkpoints and numerical metric artifacts are unchanged.

### Evidence

- data: `results/week-4/keegan/data-diagnostics`
- conventional: `results/week-4/keegan/conventional-baselines`
- original_snn_report: `results/week-4/keegan/snn-original-report`
- snn: `results/week-4/keegan/snn-baseline-separate-seeds`
- snn_report: `results/week-4/keegan/snn-detailed-report`
- small_snn: `results/week-4/keegan/snn-architecture-32`
- architecture: `results/week-4/keegan/snn-architecture-comparison`
- motion: `results/week-4/keegan/motion-analysis`
- pipeline: `results/week-4/shared/pipeline-benchmark`
- C# negative protocol evidence: `results/week-4/shared/protocol-validation/negative-results.json`

### Provenance

- Evaluation source commit: `e4d9b2701c78fe20953cd9e0f3a2f9fa15c7080d`
- Dataset SHA-256: `752b009588f3e721a8bf2f8f8fcd1cdf0f7e998446b60953dd34dd5e9e54d661`
- Commands, source/configuration hashes, seed roles, environment and figure paths are recorded in the run manifests and saved configurations.
- Permanent methods: `docs/xr-snn-design.md`, `docs/authenticated-window-interface.md` and Will's `docs/puf-layer3-design.md`.
- Pushed evaluation-results commit: `7cdbd81674740e6ff975542139766fa9e0ddd129`

### Remaining shared requirements

Will owns independent enrollment verification before HKDF, reconstruction FRR/miscorrection/noise/BER sensitivity and improvement comparisons, formal Tier-1 attack counts/uncertainty/state tests, and evidence-manifest reconciliation. Remaining shared work includes disjoint replay/audit/session-confirmation timing and any durable-storage benchmark. Final binary Unity execution has passed and is reported separately from supplemental .NET execution. Human recording remains disabled.

---

# Week 5: Tier 2 Stream Attacks and Separate Anomaly Detection

## Scope and attack placement

Will confirmed that this experiment can alter synthetic sensor data before the legitimate sender signs it, without changing his Wire Protocol 2.0 sender, verifier, or session-key policy. This models corrupted sensor input reaching a legitimate sender. It is separate from his keyless Tier-1 replay and substitution attacks, where changing authenticated bytes should fail verification. A quality-valid changed window may pass authentication because the sender legitimately tags those changed values.

I kept the existing 64-neuron SNN as a five-class motion classifier. The new supervised anomaly detector is a separate logistic-regression or random-forest model; neither motion-classifier confidence nor an authentication decision is used as its anomaly score. One accepted-window consumer supplies both models with the same immutable authenticated motion record. An anomaly flag is downstream inference metadata and cannot change the verifier's acceptance or committed sequence state.

## Reproducible plan and model evaluation

The attack plan applies nine documented sensor changes at three severity levels to each clean source, alongside one clean control. It covers position and orientation noise, drift, and jumps; timestamp jitter; dropped samples; and frozen pose. The 1,800 source windows produce 50,400 planned cases, with every transformed copy remaining in its source's train, validation, or test split. Construction status and failures are retained rather than silently dropped from the attack denominator.

The detector extracts 48 relative-pose and timing-derived measurements without using labels, split IDs, device/session identifiers, tracking flags, or attack settings as features. Training uses Session 1 and source-balanced weights. The scaler for logistic regression is fitted from training only. Three detector seeds are distinct from the motion, attack, and bootstrap seeds. Session 2 alone selects score thresholds subject to clean validation false-positive rate at most 5%; Session 3 is held out for the final evaluation. The existing SNN checkpoints remain frozen, and conventional motion models use the unchanged clean-data training recipe.

## Completed held-out results

The full construction yielded 44,899 quality-valid cases and 5,501 construction failures. Of the 16,800 planned Session 3 cases, 14,956 were quality-valid and evaluated; 1,844 failed construction before authentication. These are paired synthetic transformations of 600 held-out sources, not independent new recordings.

| Motion classifier | Clean macro-F1 | All quality-valid cases macro-F1 |
|---|---:|---:|
| Logistic regression | 0.9048 | 0.8112 |
| Random forest | 0.8936 | 0.8760 |
| 64-neuron SNN | 0.8500 | 0.7452 |

| Separate detector | Test F1 | Clean test FPR | Medium/high recall |
|---|---:|---:|---:|
| Logistic regression | 0.8424 | 5.33% | 82.85% |
| Random forest | 0.9003 | 2.94% | 87.95% |

Both detectors missed the provisional 90% medium/high recall target. The held-out clean false-positive rate for logistic regression also exceeded 5%, even though its threshold satisfied the validation constraint. Orientation drift was the largest visible gap: mean recall was approximately 5-6% for medium drift and 13-14% for high drift. Per-transform counts, confusion matrices, uncertainty intervals, and seed variation are in the saved results; a favorable pooled score does not mean every condition was detected.

The real sender/verifier accepted and released all 14,956 quality-valid test cases across 150 fresh synthetic sessions. The authenticated and paired unauthenticated paths had zero motion-prediction differences and zero anomaly-flag differences. This validates input preservation and at-most-once delivery for the configured synthetic run. It is not a measurement of PUF reconstruction availability, full-system false rejection, human motion, or detector-inclusive processing latency.

The first evaluation stopped when an authentication session expired. I traced that to the evaluation harness renewing sessions by case count without also checking elapsed session age. The corrected harness keeps Will's five-minute policy, renews before expiry, permits one fresh-session retry for an expiry before model delivery, and records a hash-chained checkpoint after each completed authenticated case. The completed run reused its saved construction outcomes, six fitted detectors, frozen validation thresholds, and unauthenticated predictions; the old in-memory authentication progress had to be repeated. The full Python suite passed 380 tests, including 17 stream-evaluation tests. The completed run's artifact hashes and saved case counts were checked.

## Evidence, provenance, and limits

The concise Week 5 account is in `results/week-5/keegan/keegan.md`; the full attack plan, method, per-case outputs, figures, and manifests are in `results/week-5/keegan/stream-attacks/`, `results/week-5/keegan/stream-evaluation/`, and `docs/tier2-stream-attacks.md`. Attack implementation was committed as `604bac8ce7dd191a18e0981daa795563cbf2dd53`; the anomaly/evaluation implementation as `57478f0967d996f7f8764589070e5c8ed63dd396`; session recovery as `40da3a388983030b7b696ce7bf2b801e0ed6903f`; completed results as `ab93d493a4b8db351be19b94e5ccf53426907996`; and stable result-file line endings as `392314314aa19f4393db66772a33a96baff642b5`.

The source windows and attacks are synthetic. Severe changes can make the original motion class ambiguous. No detector-inclusive matched latency, physical Quest performance, cross-person generalization, improved PUF reconstruction, formal Tier-1 rejection rate, or durable audit timing is established here. Human-derived motion collection remains disabled pending approval.\

## Week 5 revision provenance

| Revision | Implementation/tests | Results |
|---|---|---|
| Tier-2 accounting | `4e9f393` | `1f1ba4d` |
| Nod/still diagnostics | `be316a4` | `2e81255` |
| Complete-sequence audit | `3f143cd` | `0313709` |
| Frozen model reporting | `833a6e8` | `57ecf39` |

- Reconciled all 50,400 planned cases, including 5,501 pre-tag construction blocks, without changing the historical experiment or detector thresholds.
- Evaluated legitimate low-amplitude nod variants with frozen anomaly detectors. At one-tenth amplitude, LR/RF flag rates were 4.17%/3.06%.
- Saved 2,400 nearest-training rows. Corrected test complete-input RMS had minimum 0.517395, median 0.710372, and p95 1.100239.
- Packaged 160 per-class rows, 32 confusion matrices, six checkpoint/stopping decisions, all-seed SNN curves, and eight storage measurements. No SNN training occurred. Two fixed conventional storage refits reproduced the frozen counts.
- Passed the latest full 565-test Python suite. The targeted revision suites are included in that total.
- Retained data seed 7, the existing model seed roles, frozen validation thresholds, and reporting bootstrap seed 7017.

Evidence folders are `tier2-breakdown`, `nod-diagnostics`, `sequence-neighbors`, and `model-evidence` under `results/week-5/keegan/`. Their manifests/settings retain the exact commands, configurations, seeds, source hashes, and artifact hashes. Full commit IDs and numerical interpretation are recorded in `results/week-5/keegan/keegan.md`.

These revisions remain cross-session synthetic evaluation with fixed device profiles. Fresh v2 end-to-end timing and the remaining shared security/reliability experiments are outstanding.

---

# Week 6: Current v2 Integration and First Composite Timing

## October 5: Connector, frozen loader and functional validation

- Connected Will's current admission APIs to one simulated noisy response read and one actual BCH reconstruction, preserving the returned candidate instead of substituting enrollment truth or retrying until success.
- Connected independent pre-HKDF credential verification, trusted local authorization, HKDF/mutual confirmation and active-session window processing to one composite motion/anomaly consumer.
- Tested at-most-once accepted-event release, metadata exclusion, refused-window zero-consumer behavior and committed state after consumer failure. The shared protocol, quality, sequence, session and reconstruction policies remained unchanged.
- Implemented the frozen loader with pinned manifests, dataset/model hash checks before deserialization, training-only normalization and unchanged validation-selected anomaly thresholds. It verified five motion models and six anomaly detectors without fitting or model selection.
- Ran the predeclared 30-attempt single-read functional smoke across six fixed simulated profiles and five classes. All 30 sessions admitted; 90 accepted composite deliveries and 90 refusal controls reconciled. The run exercised clean and quality-valid pre-tag position-jump inference, bad tags, replay, a 113/120 tracking-valid sender refusal and valid traffic after refusals. Refused windows caused zero model calls.
- Saved 450 individual motion forwards and 540 detector forwards as functional invocation evidence, not new accuracy/recall or FRR estimates.
- Corrected the generated attributes file to explicit LF and recorded its line-ending-only manifest amendment. The six experimental record files and original smoke source commit were unchanged; no experiment was rerun for this correction.

## October 6: Fresh timing, saved-run diagnostics and reporting

- Implemented direct monotonic wall/thread-CPU timing and nested stage trees for fresh response-to-first-inference, complete recurring/after-refusal processing and separate rejected receiver/pre-tag controls. Recorded GC overlap, first use/warmups, environment/power conditions and a no-op observer proxy without subtracting it.
- Ran six predeclared frozen conditions with 20 validation warmups and 600 test-source attempts each. Retained all 3,720 fresh attempts, 3,720 response reads and 29,718 root traces. Each measured condition admitted 599/600 sessions and stopped one attempt at reconstruction failure, with no retries or hidden refusals.
- Verified paired admission signatures across model conditions. The repeated reconstruction refusal uses the same source/noise streams, so it is not six independent reliability failures. Rejected traffic produced zero preprocessing/model calls.
- Recorded complete recurring motion-plus-anomaly p95 of 27.7629 ms (LR/LR), 30.3028 ms (LR/RF), 52.8523 ms (RF/RF) and 51.3985/50.5355/54.1160 ms for SNN-32 seeds 7/17/27 with RF. All first, recurring and after-refusal complete measured post-window p95 values exceeded the unchanged 20 ms target.
- Kept fresh-session totals, receiver-only rejection paths and historical Week 4 motion-only timing separate. Nested stage percentiles were not added; physical acquisition, network and durable audit storage were excluded.
- Implemented read-only reporting that checked completion/hash bindings, saved quantiles, case/delivery reconciliation and every retained outlier, without model loading, inference, authentication or new timing.
- Saved 168 complete-path rows, 150 root-group summaries/maxima and all 12,621 retained slow/tail observations. Absolute >20 ms and group-p99 tail counts overlap and were not double-counted; the retained count was not interpreted as a rare-fault rate.
- Measured 90.30-92.33% recorded GC overlap at the largest measured root per condition, using clipped interval unions. The separate 2,729.3209 ms first-use fresh path spent 2,704.7969 ms in reconstruction. These locate observed activity; they do not establish complete causes or isolate collector/retained-tree overhead, scheduling, allocation, cache or power effects.
- Passed the latest full 666-test Python suite, including 24 timing-reporting tests, and verified the completed evidence's hashes and completion records before committing and pushing.
- Prepared an exact repository-path-preserving frozen-input ZIP and verification/install helper for Will: one unchanged generated dataset plus 11 model binaries. Checked the payload against pinned repository manifests; no secret credentials, verifier keys, raw responses or helper material were included.

## Configurations, seeds, commands and evidence

The corrected 1,800-window dataset remains fixed at SHA-256
`752b009588f3e721a8bf2f8f8fcd1cdf0f7e998446b60953dd34dd5e9e54d661`.
Generation seed 7 and deterministic session splits were unchanged. The smoke
configuration is `configs/week6_smoke.json`; timing is `configs/week6_timing.json`,
with existing `configs/puf_baseline.json` and `configs/authentication_v2.json`.
PUF seed 6767 uses separate manufacturing, credential and phase-specific read
domains, paired across timing conditions; keys/nonces use independent OS
randomness. Frozen motion seeds are 7/17/27 (SNN training 107/117/127);
timing detector seed is 6007, while the smoke exercises 6007/6017/6027.

The instrumented run used an HP Pavilion Plus 16-ab1xxx, Core Ultra 7 155H,
31.5 GiB RAM and Windows 11 Home 10.0.26200; Python 3.13.14, NumPy 2.5.3,
scikit-learn 1.9.1 and Torch 2.14.0+cpu. Batch/native/Torch intra-op threads
were one, GC remained enabled, and QueryPerformanceCounter reported 100 ns
resolution. AC power/heavy-app closure were self-reported; frequency, core
placement and fixed-order thermal drift were uncontrolled. Full environment
and source/configuration hashes are preserved in the manifests.

Completed run/test commands:

```powershell
python src/python/scripts/run_week6_smoke.py --config configs/week6_smoke.json --output results/week-6/keegan/frozen-model-smoke
python -u src/python/scripts/benchmark_week6_v2.py --config configs/week6_timing.json --output results/week-6/keegan/fresh-v2-timing --power ac --background heavy_apps_closed
python src/python/scripts/summarize_week6_timing.py --input results/week-6/keegan/fresh-v2-timing --output results/week-6/keegan/timing-diagnostics
python -m unittest discover -s tests -p 'test_pipeline_timing_reporting.py' -v
python -m unittest discover -s tests -v
```

Evidence is in `results/week-6/keegan/frozen-model-smoke/`,
`fresh-v2-timing/`, `timing-diagnostics/` and `test-evidence/`. Numerical
interpretation, manifest hashes and the exact provenance table are in
`results/week-6/keegan/keegan.md`; methods are in `docs/week6-end-to-end.md`.

| Completed change | Commit |
|---|---|
| Current v2 composite connector | `178738f63a7d80379b084cd664d3daa81f431078` |
| Frozen loader/smoke implementation | `7d07a4f7f2de58b64ae17f98aa9c1478a9803f14` |
| Smoke evidence and LF/hash amendment | `fa8cbf1e958c049c54261b0d5652a90251ef3bae` |
| Fresh timing instrumentation | `78f499a92f633a4793c776a070058e3a6a9a0b61` |
| Completed first timing run | `a4a9e2548fd30ee2383923dbd0de6cd5c45c587f` |
| Saved-run timing/GC reporting | `a238d70d075276f3c3f10f58044fdb4bb90ae585` |
| Completed diagnostic addendum | `cc8c86c5122ec74d4744ba41a715133b53bf342b` |

These results are a bounded instrumented software evaluation with simulated
responses and loaded synthetic windows. No training, threshold change,
architecture search, reconstruction improvement, formal varied Tier-1 study,
durable-storage benchmark, human recording or Quest deployment occurred.

## Later Week 6 diagnostics and feedback revisions

The following is a narrative addendum for completed work already evidenced in the repository. It does not rerun the studies or change their original numerical results, configurations or provenance.

- Completed the paired observer/GC diagnostic across four noise blocks, four observer/collector modes and six frozen model conditions. Retained 8,640 fresh admission attempts and 68,952 timing records. Reported 20 explicit full-GC probes and deferred cleanup separately; moving collection outside a window timer did not eliminate its system cost.
- Completed the separate reference/Windows-traced workload with 540 fresh admission attempts per process. Checked all 27 saved markers, clock alignment and zero reported event/buffer loss. Reconciled scheduling coverage and disjoint accounting for all 4,320 traced roots, retaining 2,106 observations across 144 groups and all eight roots above 100 ms.
- Examined GC overlap, ready-but-not-dispatched delay and reconstruction-stage time. All eight large traced roots overlap GC, but overlap is not proof of a sole cause. Preserved incomplete context-switch schema validation, unisolated tracing overhead and unresolved allocation/cache/power effects. Published sanitized numeric evidence, not raw private traces or sensitive OS payloads.
- Produced saved-data stage accounting for all 29,718 original roots. Kept directly measured fresh and recurring totals separate instead of summing stage percentiles. Clarified the single-read BCH(63,36,t=5), 32-bit pilot configuration behind the 599/600 measured admissions per condition; successful-path quantiles are conditional on admission, and the paired refusal is not six independent FRR observations.
- Completed source-aware Tier-2 outcome reporting without refitting, retuning, inference or authentication. Reconciled 50,400 planned cases as 44,899 quality-valid and 5,501 pre-tag blocks: 3,493 timestamp-gap and 2,008 non-increasing-timestamp blocks. Retained 14,956 accepted test cases from 600 source windows and 2,000 shared source-bootstrap draws; derivatives of a source stay together rather than being counted as independent recordings.
- Reported frozen medium/high recall of 82.85% for logistic anomaly and 87.95% for forest anomaly, with source-aware intervals and per-attack/severity misses. Clean FPR remained 5.33% and 2.94%. Uncertainty reporting changed, not the historical point estimates or thresholds.
- Used stage accounting to identify exact quality-check arithmetic as one shared application bottleneck. Implemented and tested an opt-in dyadic-arithmetic candidate that preserves the reference decisions, then measured a bounded AB/BA comparison with unchanged data, models, thresholds and observer boundaries. The protocol default stayed unchanged.
- Reconciled four workers, 1,800 fresh attempts, 15,126 timing roots and 768 sustained same-session windows. Paired public input/output/state signatures matched; rejected windows made zero model calls. Logistic/logistic candidate recurring p95 was 14.2551/15.3827 ms, versus its matched reference's 27.4285/25.1534 ms. Candidate fresh p95 remained 22.2278/23.4115 ms; forest-anomaly configurations still missed the target.
- Reported cleanup, closed-loop capacity and coarse resource observations alongside the candidate timings. GC stayed enabled. The two reused-source blocks do not establish a population confidence interval, deployment throughput, memory advantage, hard deadline or general removal of latency outliers.
- Consolidated the faculty-feedback response, evaluation draft, one-page brief, claim/evidence/limitation mapping and release-evidence index. Preserved historical partial benchmarks as comparisons and separated my completed timing/Tier-2 work from Will's remaining reconstruction/protocol experiments and shared access decisions.

Evidence: [observer/GC diagnostic](../../results/week-6/keegan/observer-experiment/diagnostic-report.md), [sanitized OS accounting](../../results/week-6/keegan/windows-os-evidence/windows-os-evidence.md), [stage accounting](../../results/week-6/keegan/stage-accounting/stage-accounting.md), [source-aware Tier-2](../../results/week-6/keegan/tier2-source-uncertainty/tier2-source-uncertainty.md) and [bounded exact-quality comparison](../../results/week-6/keegan/quality-benchmark/quality-benchmark.md). Their manifests retain the commands, seeds, configurations and hashes; this addendum is not a fresh experiment.

---

# Week 7: Reproducible Setup, Evidence Receipt and Scoped Validation

## Completed local work

- Audited pinned public evidence, critical source/configuration identities and frozen model bytes without deserialization or inference. Kept local identity/completion checks distinct from a complete shared-release or independent experiment-recomputation claim.
- Recorded the observed Windows x64 / CPython 3.13.14 dependency profile. Verified 36 exact external wheel hashes and static dependency closure, then checked an offline project build/install in a separate environment: 57 source/build inputs, 55 installed project files and 37 distributions. Preserved the working environment and historical requirements; the observed Matplotlib 3.11.2 differs from the historical 3.10.6 pin.
- Validated the supported source-checkout workflow, while leaving standalone installed-wheel application operation unvalidated. A clone does not supply the generated dataset or 11 frozen model binaries; trusted originals still require hash verification before loading.
- Recorded the original clean root scope of 964 passing tests in 54 modules. Expanded explicit discovery to 1,035 selected tests in 58 modules at source `3bb91b2`, with zero failures, errors or skips. The additional 71 were credential-verifier harness 7, reconstruction harness 22, alternatives harness 17 and current-v2 Tier-1 harness 25. The earlier 964 are included, not added again.
- Verified Will's compact formal-evidence handoff and exact source snapshots, and restored four original compatibility documents with byte-preserving line-ending rules. Tier-1's primary manifest has 12 included entries verified and 12 omitted; reconstruction alternatives has 43 included and six omitted. The manifests were received, but full raw-artifact closure and my independent raw-outcome recomputation remain incomplete.
- Verified the separately supplied original 18-file, 80-attempt NONFORMAL reconstruction fixture and prepared exact historical source inputs. Kept fixture truth and raw logs private; did not regenerate missing historical inputs, retrain models or change the original Python 3.12.4 version guard.
- Executed the unchanged 27-test formal-readiness module under the separate clean 3.13.14 profile. The corrected real-Git diagnostic recorded 24 passes, two failures and one error, with no skips. All three nonpassing cases stop at the historical version guard; that is not proof of algorithm incompatibility, but operations behind the guard are not validated as compatible either.
- Preserved the first diagnostic and intermediate setup failures. Two first-run errors came from missing Git provenance and passed after correcting the context; path-length and overstrict status checks stopped before tests. Repeated executions cover the same 27 identities and are not additive. Legacy Tier-1-v1's 48 tests remain Will-reported historical evidence, not newly executed current-v2 validation.
- Published sanitized result/count/provenance metadata with explicit incomplete/negative status instead of calling the diagnostic a full pass. Updated the current study/release status, evaluation draft, preliminary brief and Week 7 results summary without altering historical checkpoint documents or manifests.

## Evidence and publication checkpoints

| Checkpoint | Publication commit | Scope / evidence |
| --- | --- | --- |
| Observed setup and original clean tests | `f0fbfb1` | [Setup evidence](../../results/week-7/keegan/release-readiness/manifest.json); setup/test source `c62ff15` |
| Exact document restoration and partial handoff | `3bb91b2` | [Receipt](../../results/week-7/keegan/shared-handoff-receipt/README.md); received subset, not full raw closure |
| Expanded selected test validation | `e7c04a1` | [1,035-test scope](../../results/week-7/keegan/expanded-test-validation/README.md); execution source `3bb91b2` |
| Partial interpreter diagnostic | `0895f92` | [27-test record](../../results/week-7/keegan/reconstruction-compatibility/README.md); original guard/source/fixture retained |
| Current documentation/reporting pass | `509a0ce` | [Reporting index](../../results/week-7/keegan/reporting-index.json); documentation only, no new tests or experiments |

A publication commit is not automatically an experiment's execution source. Retained upstream manifests identify their original boundaries, not an assertion that every later working-tree file remains unchanged. Test counts describe tested categories/properties, not security completeness. Durations of tests or automated runs are not a record of my working hours.

Current narrative reports: [Week 7 results](../../results/week-7/keegan/keegan.md), [study status](../week7/study-status.md), [release status](../week7/release-status.md), [evaluation draft](../week7/evaluation-draft.md) and [preliminary brief](../week7/preliminary-results-brief.md). The reporting pass is complete locally; this narrative update does not claim new slide work or add time entries.

## Remaining ownership and decisions

- **Will:** reconcile the old 1.625% nominal FRR and the alternatives baseline's 59/6,000 (0.9833%) as different studies; integrate provisional majority-3 and evaluate independent/shared noise with denominators, uncertainty, wrong candidates, verification refusals, credential format and latency together. Standalone majority-3's 6/6,000 (0.10%) is not an integrated-v2 result.
- **Will/shared:** provide the actual [protocol/key-custody specification](../authentication-v2-protocol-spec.md) with the submission and complete the same-policy provisioned-random-credential control. Hold data, message format, HMAC, models and verifier policy fixed; acknowledge the separate verifier/admission secrets and exact-next-sequence availability limitation.
- **Shared:** close remaining original-evidence access/verification decisions and review the draft evaluation and one-page brief. The partial 3.13 diagnostic requires a separately versioned support decision or continued use of the original historical interpreter; it must not be converted into a pass by weakening the guard.
- **Faculty/lab/institution:** specify headset custody/access, logger-validation permission, human-data authorization and allowed fields/storage/access/retention/transfer before recording. No human recording, Quest deployment or complete shared release is claimed.
- **My remaining wrap-up:** update the presentation and prepare the dated hours log separately. No further tracing or architecture search is implied by this narrative update.

---

# Hours and Work Log

Hours below don't include pre employment work. Those were my test trial hours.

## Tuesday, September 1, 2026 - 3.08 hours

### 1:00 PM - 2:10 PM - 1.17 hours

- Read Bäßler et al.'s SNN abnormality-detection paper.
- Studied how an SNN can identify unusual time-series patterns.
- Used the paper to support adding abnormality detection to the project.
- Separated motion classification, abnormality detection, and authentication.
- Added the paper to the literature table and presentation.

### 8:15 PM - 10:10 PM - 1.92 hours

- Drafted the first research specification.
- Refined the research question.
- Documented the 5 motion classes and initial trial plan.
- Added the 2-second window and 60 Hz target.
- Separated authentication attacks from sensor abnormalities.
- Added the first evaluation measurements.
- Organized and corrected the references.


## Wednesday, September 2, 2026 - 2.92 hours

### 6:25 PM - 9:20 PM - 2.92 hours

- Finished the first research specification.
- Made the data plan more specific.
- Clarified the jobs of the PUF, authentication layer, classifier, and abnormality detector.
- Explained the architecture and responsibility split to Will.
- Finished the PUF and authentication slides with Will's information.
- Revised the slide wording and terminology.
- Updated Responsibilities, and first month plan.
- Checked that the slides and specification matched.
- finished up all slides, onboarded will

## Thursday, September 3, 2026 - 0.75 hours

### 1:00 PM - 1:45 PM - 0.75 hours

- Weekly meeting
- Talked about Dr. Garcia & Sadman Italy trip, what to do the next week
- Listened to Zeeshawns presentation about bit flipping & bypassing security features within LLMs

## Saturday, September 5, 2026 - 0.75 hours

### 1:05 PM - 1:50 PM - 0.75 hours

- Read Dr. Garcia's full feedback
- Identified the difference between our plan and an implementation-ready specification
- Listed the required changes
- Planned how the 4 system conditions could use the same data and splits.

## Monday, September 7, 2026 - 5.55 hours

### 9:26 AM - 12:03 PM - 2.62 hours

- Redesigned the repository completely
- Separated code, schemas, configurations, tests, documentation, and results.
- Identified which files belong in Git and which are generated locally.
- started on markdowns, did ones for data, overall project
- Reviewed four additional papers on SNN motion classification, XR authentication, system latency, and adversarial robustness to help refine our literature matrix, model comparisons, threat model, and evaluation plan.

### 1:30 PM - 4:26 PM - 2.93 hours

- Updated the research log formatting, started on my research log
- Turned Dr. Garcia's feedback into specific technical changes.
- Updated the literature review structure.
- Replaced the research-gap statement.
- Defined logistic regression and random forest as the first models.
- Planned a fair comparison using the same data, splits, and seeds.
- Drafted the first SNN settings.
- Defined the supervised normal-versus-suspicious experiment.
- Organized attacks into 3 tiers.
- Drafted starting accuracy, security, and latency targets.
- Separated the 2-second recording period from processing latency.
- Put this information in our new Spec and my research log

## Tuesday, September 8, 2026 - 3.73 hours

### 3:50 PM - 4:39 PM - 0.82 hours

- Created faculty decision memo
- Did research to come to my decisions
- Updated what questions we still have
- Did quest logging markdown

### 5:54 PM PM - 8:49 PM - 2.92 hours

- Created generator.py & validation.py
- Created markdown for xr snn
- Created generate_data.py
- Created validate_data.py
- Created all schemas
- Created test_data.py
- Created test_splits.py
- Tested all tests
- Fixed file path and environment issues
- Generated 1.8k syntehhetic head motion windows, checked data format, timestamps, tracking quality, train/test seperation
- All 1.8k windows passed validation and all 5 automated tests passed
- Updated week 2 results markdown

## Wednesday, September 9, 2026 - 3.06 hours

### 6:25 AM - 9:29 PM - 3.06 hours

- Redid my portion slideshow, all slides are now actual slideshow ready
- Added a custom theme that I made all slides match and did the flow chart for the project
- Changed up information to update our metrics we decided on this week
- Created speaker notes for each slide, with exactly what I wanted to say / include for presenting
- Updated research log, add instructions to my results
- Added week 2 slides, aka the stuff I did in the repo / my scripts and what they do
- Practiced presenting each slide

## Thursday, September 10, 2026 - 1.28 hours

### 12:55 PM - 2:12 PM - 1.28 hours

- Weekly meeting
- Listened to Neal presentation on his project with Zeeshawn
- Listened to Amruth's research he did this week to help Sadman
- Presented SNN + PUF week 1 & 2 progress with Will, answered questions
- This presentation went over the amount of time it should've taken. I will make sure to improve on that next presentation

### Sunday, September 13, 2026 - 2.88 hours

#### 9:02 pm - 11:55 pm - 2.88 hours

- Added logistic regression and random forest classifiers using 840 relative position and quaternion features per window
- Kept labels, IDs, timestamps, and other metadata out of the model input
- Added five classifier processing tests covering features, metadata exclusion, quaternion continuity, split separation, and incomplete windows
- Used the previously validated Week 2 synthetic dataset as the initial classifier input
- Updated the dataset filename and fixed a Matplotlib plotting error
- Both models correctly classified all 600 synthetic test windows, although this does not represent expected performance on real Quest data.
- Logistic regression reached 0.5417 ms p95 latency. Changing random forest to one thread reduced its p95 from about 65 ms to 22.4288 ms, slightly above the 20 ms target.

### Monday, September 14, 2026 - 2.67 hours

#### 5:10 PM - 7:50 PM - 2. 67 hours

- Talked to zeeshawn and  confirmed that five Quest headsets are currently available, not 6. One has been missing for months
- Met with lab manager Tessa received permission from Tessa to take Quest 3 headset labeled number 2 home for project work
- Created a new Windows user on the lab computer so my project files and accounts would be separate from those of other researchers.
- Spent a large part of the session troubleshooting the new Windows account because it repeatedly loaded into a black screen. The computer had to be force restarted twice before the account became usable.
- Created  Unity Hub account
- Installed Unity 6.6 6000.6.0f1 with Android Build Support, the Android SDK and NDK tools, and OpenJDK.
- Confirmed that Git was installed, it was with version 2.51.0.windows.1 Python was not installed, but it is not currently required because Python development is being completed on my personal laptop.
- Created a Meta developer account and checked for a lab organization invitation. No invitation or organization membership was visible. Spoke with Zeeshawn and he said there wasn't one for his Quest 3 work either
- Attempted to configure Meta Horizon software but encountered an unexpected download location error, then talked with Zeeshawn and he said I was supposed to skip it, so I didn't inquire further on that issue. When 
- Cloned the shared PUF-SNN GitHub repository onto the lab computer using PowerShell, had to debug since some issues came up
- Created the initial `QuestLogger` Unity project inside the repository.
- Confirmed that Input System 1.20.0 was installed and identified that XR Plug in Management and OpenXR still need to be installed
- After a lot of issues, located and ran Unity’s bundled ADB tool. ADB started correctly, but Headset 2 did not appear in the connected device list, so USB debugging and device recognition still need to be completed, I will be doing this tomorrow
- Corrected the Unity project location to `src/quest-logger/QuestLogger` and reopened it from its new location in Unity Hub
- Configured my Git author information locally for the repository
- Committed but didn't push the initial Unity project, including its Assets, Packages, and ProjectSettings files. I thought I pushed it but forgot to verify, as soon as I'm in the lab tommorrow I will.

## Tuesday, September 15, 2026 - 4.98 hours

### 5:10 PM - 7:03 PM - 1.88 hours

- Returned to the lab computer and successfully pushed the initial Unity Quest Logger project after the previous push failed
- Confirmed that the Unity Assets, Packages, and ProjectSettings files reached GitHub
- Pulled the updated repository onto my personal laptop and verified the Unity project location
- Reviewed Dr. Garcia’s complete feedback on the Week 2 synthetic-data work
- Identified the missing configuration, schema, testing, provenance, figures, and results requirements
- Planned the necessary changes while keeping the primary experiment labeled as cross-session rather than cross-device

### 8:05 PM - 11:11 PM - 3.10 hours

- Updated `pilot.json`, the Quest window schema, the synthetic generator, the validator, and the XR / SNN documentation
- Clarified the motion-generation settings, data fields, units, valid ranges, tracking rules, and current device / session limitations
- Expanded `test_data.py` and `test_splits.py` from 5 tests to 21 tests covering schema validity, sample ordering, quaternions, tracking thresholds, identifiers, and split leakage
- Added `analyze_synthetic_data.py` to generate reproducible tables, figures, environment details, hashes, and test evidence
- Regenerated and validated 1,800 synthetic windows and 216,000 samples - all 21 tests passed with no validation errors
- Confirmed that the saved dataset matched fixed-seed regeneration and had zero prohibited identifier overlap
- Generated the sample window, JSON and Markdown evidence reports, representative trajectory figure, and device/session comparison figure
- Updated the README, Week 2 results, and research log with the commands, commit ID, dataset hash, evidence, interpretation, and limitations
- Updated `train_baselines.py` to record the machine, software environment, timing method, warm-up count, prediction count, source commit, and working-tree status
- Reran all five baseline-processing tests and both conventional classifiers from a clean commit; all tests passed and both models retained perfect classification scores
- Recorded the updated latency results: 0.3896 ms p95 for logistic regression and 21.6515 ms p95 for random forest
- Updated the Week 3 results and research log with the reproducible timing environment and provenance

## Wednesday, September 16, 2026 - 3.17 hours

### 4:55 PM - 8:05 PM - 3.17 hours

- Created the Unity Quest logger models, head-pose capture, window processor, JSONL writer, and trial controller scripts
- Used `Application.onBeforeRender` to queue position, quaternion, tracking-valid, tracking-state, and monotonic timestamp values without writing files during capture
- Added linear position interpolation and quaternion SLERP to create exactly 120 ordered samples for each 2 second window
- Added rejection rules for timestamp gaps above 50 ms, insufficient capture coverage, and tracking validity below 95 percent
- Added deterministic prompt, capture, and rest scheduling for the five head-motion classes
- Added Unity assembly definitions and three EditMode tests for sample generation, timestamp-gap rejection, and tracking-quality rejection
- Added `validate_quest_log.py` so future logger JSONL files can be checked with the existing schema and quality rules.
- Updated the Quest logger documentation and reformatted the C# files to match the existing project style.
- Installed Unity 6.6.1f1 with Android Build Support, OpenJDK, and the Android SDK and NDK tools.
- Opened and upgraded the existing `QuestLogger` project on my personal laptop
- Installed XR Plug-in Management, OpenXR, and Unity OpenXR support for Meta Quest
- Activated the Meta Quest build profile and completed the required XR Project Validation fix
- Confirmed that the Unity project compiled without Console errors
- Ran the Quest logger EditMode tests successfully and saved the test results as Week 3 evidence
- Kept human-derived recording disabled - no headset motion data was collected or retained
- Finished week 3 new presentation, based on new week 3 results, as last week Will and I presented

## Thursday, September 17, 2026 - 0.92 hours

### 1:05 PM - 2:00 PM - 0.92 hours

- Agenda for this week, word of the week
- Watched both presentations, first about the Kirchoffs key, then about digital twins

## Sunday, September 20, 2026 - 3.22 hours

### 6:52 PM - 10:05 PM - 3.22 hours

- Reviewed the entirety of Dr. Garcia's feedback
- Reviewed the Week 3 baseline results after the original perfect classifier scores were diagnosed as fixed-template leakage
- Updated the synthetic generator and reran the data generation, validation, Python tests, and baseline diagnostics
- Confirmed that all 28 Python tests passed, the regenerated 1,800-window dataset passed validation, and the corrected baseline results were about 0.90 test accuracy instead of 1.0000
- Documented the original 480 exact training to test orientation matches and confirmed that the corrected data had zero exact orientation or combined-feature matches
- Reviewed the updated classifier latency measurements, including preprocessing plus inference p95 values below the provisional 20 ms classifier-stage target
- Fixed the Unity Quest logger test and writer issues, then confirmed that all 9 Unity EditMode tests passed.
- Updated my Week 3 results documentation and research log with the corrected baseline results, diagnostic evidence, test totals, logger results, and current limitations
- Updated the Week 3 slideshow content and speaker notes so the slides use the corrected metrics, explain the original leakage issue, replace the outdated 3-test result, and show the correct next Tier 1 integration work before beginning the SNN baseline

## Monday, September 21, 2026 - 3.35 hours

### 9:15 PM - 12:36 AM - 3.35 hours

- Confirmed the shared authenticated-window design with Will, including that HMAC-SHA-256 covers the complete canonical protected object, motion values use fixed eight-decimal strings, and the authentication tag remains outside the protected object
- Confirmed that I am responsible for building the validated motion payload and controlling entry into inference, while Will is responsible for connecting the reconstructed credential, session-key derivation, and verifier logic
- Added the strict authenticated-window JSON schema and documented the versioned interface between the Quest motion pipeline and authentication layer
- Implemented deterministic Python serialization using sorted compact UTF-8 JSON, fixed eight-decimal motion strings, round-half-even behavior, and negative-zero normalization
- Added input checks that reject short windows, tracking coverage below 95 percent, invalid sample structures, and nonfinite motion values before authentication
- Added a shared test-only golden vector containing the canonical protected message, schema-valid authenticated envelope, expected SHA-256 hash, and expected HMAC-SHA-256 tag
- Confirmed that the generated canonical message contains 24,308 bytes and has SHA-256 hash `87c89fca1426ed031788192fbcee551e91036f5d72301da4a7d5137f63bfdf2d`
- Added the Python inference gate so rejected authentication decisions cannot reach feature processing or classification
- Added tests confirming that verifier results must match the correct device, session, window, and sequence number before the motion payload can proceed
- Added the Unity canonical message writer and confirmed that Unity produces the same canonical SHA-256 value as Python
- Ran all eight Python window-message and golden-vector tests successfully
- Ran all four Python inference-gate tests successfully
- Ran all 13 Unity EditMode tests successfully, including the four new canonical-serialization tests
- Saved the generated shared artifacts, Python test evidence, and Unity Test Runner screenshot in the Week 4 results folders
- Committed and pushed the initial authenticated-window interface as `e1c4bf4775e1b4c63657167f46edc5d6e7e72cee`
- Committed and pushed the cross-language serialization, inference-gate, tests, and evidence as `9bb890c84a23dfef2ecf087292e5d772328c92c5`
- Updated the Week 4 results and research log with the recorded evidence, limitations, and repository provenance

## Wednesday, September 23, 2026 - 4.92 hours

### 7:03 PM - 11:58 PM - 4.92 hours

- Reviewed the completed authentication-to-classifier integration with Will and confirmed the final division of responsibilities
- Updated my work from the initial authenticated-window prototype to the final Wire Protocol 2.0 classifier boundary
- Confirmed that rejected, modified, replayed, low-quality, and incorrectly attributed windows cannot reach the classifier
- Confirmed that accepted windows are released exactly once as 120 samples containing seven relative-pose channels
- Ran all 12 classifier-integration tests successfully
- Created the deterministic recurrent SNN configuration using three random seeds
- Implemented the SNN data loader using the existing training, validation, and testing sessions
- Kept labels, identifiers, timestamps, tracking values, and split metadata out of the SNN input
- Added training-only normalization and checks for input shape, split separation, metadata exclusion, and reproducibility
- Implemented the recurrent leaky integrate-and-fire model, training loop, early stopping, evaluation metrics, confusion matrices, and CPU latency measurements
- Added and ran 14 SNN data, model, and authenticated-integration tests successfully
- Ran the official three-seed SNN baseline using the corrected synthetic dataset
- Recorded mean test accuracy of 85.50 percent and mean test macro-F1 of 85.51 percent
- Confirmed that the SNN finished 4.81 percentage points below logistic regression and met the provisional maximum five-point gap
- Recorded mean median inference latency of 9.7660 ms and mean p95 inference latency of 14.5208 ms
- Reviewed the combined confusion matrix and identified still motion and shake as the most difficult classes
- Saved the SNN metrics, training histories, confusion matrices, latency evidence, environment information, and reproducibility manifest
- Updated the Week 4 results, XR and SNN design, pilot configuration, limitations, and research documentation
- Corrected the Week 3 baseline slide by removing the misleading perfect confusion matrix from the original flawed dataset
- Updated the Week 3 validation slide to remove next steps that were completed during Week 4
- Added a shared slide explaining the final authenticated classifier boundary and the ownership split between Will and me
- Added slides covering the SNN architecture, training configuration, three-seed results, conventional-model comparison, and inference latency
- Added the combined SNN confusion matrix and explained the largest class errors
- Added a Week 4 validation and scope slide separating completed work from remaining real-Quest, total-latency, and abnormality-detection work
- Added speaker notes and matched the new diagrams and slides to the existing presentation style

## Sunday, September 27, 2026 - 6.16 hours

### 4:15 PM - 6:52 PM - 2.62 hours

- Reviewed Dr. Garcia's Week 4 feedback and separated my synthetic-motion, SNN, and classifier-interface revisions from Will's reconstruction and formal authentication evaluation
- Expanded the generator documentation to explain movement amplitude, speed, starting pose, timing, noise, drift, return behavior, still motion, and synthetic device/session variation
- Implemented full-window content hashes that compare motion, relative timestamps, tracking, and sample structure across every split pair without relying on labels or identifiers
- Added nearest-neighbor diagnostics using relative-position RMS and sign-invariant quaternion rotation distances to compare the original and corrected datasets
- Added regression tests for copied windows with changed identifiers, small numerical jitter, timestamp offsets, quaternion signs, metadata exclusion, and split preservation
- Separated the recorded data, initialization, training/shuffle, attack, and PUF seed roles, while documenting that the fixed session split does not use a random seed
- Added detailed SNN reporting for per-seed and pooled precision, recall, F1, confusion matrices, training curves, best checkpoints, stopping epochs, parameter counts, and timing scope
- Added the predefined 32-neuron configuration and reporting checks for the 32-versus-64 comparison, keeping Session 2 as the model-selection split
- Implemented conventional feature ablations, paired motion transformations, and a targeted nod-amplitude/speed experiment without changing the main seven-channel SNN input
- Documented the final binary layout, authenticated fields, preprocessing boundary, sequence policy, rejection behavior, and audit-record scope
- Added C# negative protocol vectors and Python checks for controlled rejection, zero classifier calls, unchanged sequence state, and acceptance of the next valid window
- Added matched classifier-only and authenticated pipeline benchmarks, including accepted/rejected paths, serialization, HMAC primitives, and separately scoped synthetic session setup
- Ran all 74 targeted Python tests and 15 Unity EditMode tests successfully, completed the supplemental .NET checks, saved the evidence, and committed the revision source

### 9:14 PM - 12:41 AM - 3.54 hours

- Ran the original-versus-corrected data diagnostics and confirmed zero corrected full-window duplicates across the training, validation, and testing split pairs
- Reviewed the nearest-neighbor distributions and confirmed that the corrected trajectories no longer reproduced the original near-identical orientation patterns
- Reran the five-seed conventional baselines and saved complete per-class results, pooled confusion matrices, refreshed latency measurements, and leakage controls
- Ran the separately seeded 64-neuron SNN and the predefined 32-neuron comparison, saving checkpoints, training histories, metrics, confusion matrices, configurations, and provenance
- Reviewed the training curves and validation-only architecture selection, recording that the 64-neuron result missed the five-point macro-F1 target while the 32-neuron ablation met it
- Analyzed quaternion-only, quaternion-plus-angular-velocity, and relative-pose feature results, including the effect of training-only scaling on logistic regression
- Examined representative correct and incorrect nod/still trajectories and measured sensitivity to amplitude, speed, initial orientation, and timing changes
- Reviewed accepted and rejected pipeline timings, confirmed matching accepted predictions, and documented the large latency outliers and excluded reconstruction, capture, network, and durable-storage costs
- Ran the full Python repository suite successfully with 322 tests and saved the console evidence
- Checked result completion markers, dataset consistency, source provenance, and artifact hashes while preserving the original leakage finding and earlier SNN baseline
- Corrected the fixed SNN conclusion in the reporting code, amended the detailed report and matching manifest, and kept the numerical metrics and trained models unchanged
- Updated my results summary, research log, and XR/SNN design documentation with the architecture comparison, pipeline timing, validation evidence, and remaining limitations
- Updated the slideshow tables, confusion matrices, validation evidence, conclusions, and speaker notes, including the leakage, motion-sensitivity, nod/still, and pipeline-latency findings

## Monday, September 28, 2026 - 3.31 hours

### 5:47 PM - 7:43 PM - 1.93 hours

- Confirmed with Will that Tier-2 changes belong before the legitimate sender creates an authentication tag, while his Tier-1 work covers replay and substitution after authentication
- Implemented the deterministic stream-attack plan with nine sensor-change types, three severity levels, and one clean control per source window
- Preserved source-window and session split assignments, documented the configured perturbation ranges, and kept attack metadata out of the authenticated motion and model features
- Added schema and quality checks so malformed or unconstructable changes remain recorded as construction failures rather than being mistaken for detector successes
- Added stream-attack and accepted-boundary tests, checked reproducibility and isolation from Will's verifier state, and committed the attack implementation around 7:39 PM

### 8:45 PM - 10:08 PM - 1.38 hours

- Built the separate 48-feature anomaly data path and logistic-regression/random-forest baselines without changing the existing five-class SNN classifier
- Used source-balanced Session 1 training, three distinct anomaly seeds, and Session 2-only threshold selection under the clean validation false-positive constraint
- Implemented paired held-out motion and anomaly evaluation using the same changed sensor window in unauthenticated and sender/verifier-accepted conditions
- Added tests for feature exclusions, training-only fitting, split preservation, threshold selection, and exactly matched accepted model inputs
- Committed the anomaly/evaluation implementation around 9:10 PM, generated the complete attack plan, and began the long evaluation run

## Tuesday, September 29, 2026 - 5.35 hours

### 12:09 PM - 2:13 PM - 2.07 hours

- Diagnosed the interrupted evaluation: the harness rotated sessions by case count, but a session could expire by elapsed time before that limit
- Preserved the completed construction, fitted detector models, validation thresholds, and unauthenticated predictions rather than rerunning or retuning them
- Added conservative age-based renewal, a single fresh-session retry for expiry before inference, and per-case hash-chained authentication checkpoints
- Added recovery checks for saved source/configuration/model artifacts, case order, detector flags, and accepted-delivery evidence
- Ran the updated targeted tests and the full 380-test Python suite, then committed the expiry/recovery fix around 2:11 PM

### 7:05 PM - 8:58 PM - 1.88 hours

- Resumed the held-out evaluation from the saved stages and completed authentication and model delivery for all 14,956 quality-valid test cases
- Reconciled the 50,400 planned cases with 44,899 quality-valid constructions and 5,501 construction failures, including 1,844 test-split construction failures
- Compared motion macro-F1 before and after synthetic stream changes and reviewed the separate anomaly precision, recall, F1, and clean false-positive rates
- Confirmed that both detector families missed the provisional 90% medium/high recall target and identified orientation drift as a major weakness
- Verified zero motion-prediction and anomaly-flag differences between paired accepted and unauthenticated conditions, then committed the completed result artifacts around 9:00 PM

### 9:22 PM - 10:46 PM - 1.4 hours

- Verified the completed Week 5 evaluation, including case counts, authenticated delivery, the completion marker, and 22 artifact hashes.
- Added a line-ending rule to preserve result hashes across checkouts and pushed the result commits.
- Updated the Week 5 results summary and corrected outdated wording in the Tier-2 design and project specification.
- Corrected the authentication-to-classifier slide to describe at-most-once release.
- Added two Week 5 slides covering the stream-attack boundary and held-out classifier/anomaly-detector results, with diagrams and speaker notes.

## Sunday, October 4, 2026 - 4.32 hours

### 3:21 PM - 4:50 PM - 1.48 hours

- Reviewed the faculty feedback and separated my Tier-2 reporting revisions from Will’s reconstruction and authentication responsibilities.
- Implemented reporting that reconciles the attack plan, construction outcomes, saved predictions, and authenticated deliveries without rerunning the original experiment.
- Accounted for all 50,400 cases, including the 5,501 pre-tag failures caused by excessive timestamp gaps or non-increasing timestamps.
- Added per-attack and severity tables showing eligible cases, detector detections and misses, clean false positives, and motion-classification degradation.
- Added confidence intervals and paired bootstrap comparisons while documenting the limitations of shared synthetic sources and repeated model seeds.
- Verified that anomaly thresholds remained frozen, ran the reporting tests and full Python suite, and committed the implementation and generated breakdown.

### 7:22 PM - 10:12 PM - 2.83 hours

- Implemented nod/still diagnostics using the existing amplitude and speed conditions, reusing conventional and SNN classification results.
- Defined nominal nod amplitudes in degrees and meters and documented how noise, drift, and other variation affect observed motion.
- Scored the frozen anomaly detectors without retraining or changing thresholds, examining whether low-amplitude legitimate nods were incorrectly flagged.
- Saved sensitivity curves, representative trajectories, observed motion statistics, and the interpretation of nod/still ambiguity.
- Implemented the complete 120 × 7 nearest-training analysis with training-only normalization and precisely defined orientation and sequence-distance metrics.
- Compared validation and test windows against training references, reconciled historical orientation results, and preserved the original leakage evidence.
- Added per-class and per-seed model reporting, complete confusion matrices, all-seed SNN training curves, and verified checkpoint-selection and stopping decisions.
- Documented the LIF equations, surrogate gradient, reset policy, temporal readout, parameter counts, and validation-only selection rules.
- Measured SNN checkpoint sizes and reproduced the fixed conventional recipes for storage measurements, confirming their saved results and fitted complexity.
- Verified artifact hashes and completion records, passed the latest 565-test Python suite, and committed the diagnostic implementations and results.
- Updated the presentation to explain the Tier-2 construction failures, per-condition detector limitations, and unchanged validation-selected thresholds.
- Added the nod/still sensitivity and complete-sequence similarity findings, using the saved figures and clearly stated units.
- Updated the model comparison and speaker notes with per-seed evidence, model sizes, and the constrained SNN conclusion.
- Clarified the historical authentication boundary and separated completed results from outstanding fresh v2 timing and security evaluation.

## Monday, October 5, 2026 - 1.62 hours

### 1:32 PM - 3:09 PM - 1.62 hours

- Connected the existing v2 credential-admission process to authenticated motion classification and anomaly detection through one composite consumer.
- Added integration checks for fail-closed behavior, at-most-once delivery, and prevention of inference after rejected authentication.
- Implemented frozen-model loading with artifact-hash, training-only normalization, and validation-threshold checks.
- Completed the functional smoke experiment with 30 fresh admission attempts and 90 accepted composite deliveries using five motion models and six anomaly detectors.
- Checked bad-tag rejection, replay rejection, tracking-quality refusal, authenticated pre-tag position changes, and acceptance of subsequent valid traffic.
- Corrected result-hash and line-ending handling without changing the experimental records.
- Passed 27 pipeline tests, 21 frozen-pipeline tests, and the latest 614-test full Python suite.
- Saved the configuration, documentation, test evidence, and smoke results, then committed and pushed the three checkpoints: `178738f`, `7d07a4f`, and `fa8cbf1`.
- Kept the experiment limited to functional validation; no retraining, threshold selection, formal attack evaluation, or latency benchmark occurred.

## Tuesday, October 6, 2026 - 2.37 hours

### 12:17 AM - 1:58 AM - 1.68 hours

- Implemented and tested fresh v2 timing across credential reconstruction, independent verification, session establishment, authentication, and composite inference.
- Ran the six frozen model combinations without retraining or changing anomaly thresholds.
- Reconciled 3,720 fresh admission attempts and 29,718 timing records, retaining refusals and confirming zero model calls on rejected windows.
- Reviewed complete-path latency results and saved the configurations, environment, hashes, and reproducibility evidence.
- Implemented reporting for complete-path p50, p95, p99, and maximum latency, with accepted and rejected paths kept separate.
- Reconciled 12,621 retained outlier observations and preserved every group maximum without double-counting overlapping categories.
- Examined garbage-collection overlap and first-use reconstruction delays while distinguishing measured observations from unproven causes.
- Ran reporting tests and the full Python suite, then committed and pushed the reporting implementation and evidence.

### 3:34 PM - 4:15 PM - 0.68 hours

- Updated the Week 6 results summary and end-to-end methods with the completed integration and timing findings.
- Revised the project specification, XR/SNN design, and paper outline to distinguish fresh-session costs from recurring-window processing.
- Documented excluded acquisition, network, and durable-audit costs, along with the failed complete-path latency target and remaining shared requirements.
- Reviewed the Markdown changes and committed and pushed the documentation checkpoint.

## Wednesday, October 7, 2026 - 5.08 hours

### 12:52 AM - 2:31 AM - 1.65 hours

- Implemented and tested paired controls for retained timing records, streamed records, root-only timing, and temporarily deferred automatic garbage collection.
- Built the reproducible experiment runner with paired inputs, separate worker processes, and checks for unchanged functional outcomes.
- Completed four paired blocks across six fixed model conditions, preserving 8,640 admission attempts and 68,952 timing records.
- Reviewed 20 explicit full-GC probes and recorded deferred cleanup costs separately from window timings.
- Preserved all refusals and slow observations and documented why deferred collection was a diagnostic control rather than a production performance fix.
- Added Week 6 slides covering the v2 admission-to-inference workflow, frozen-model smoke results, and fresh-session/composite timing.
- Added the latency percentiles, missed 20 ms target, timing exclusions, and historical motion-only comparison to the slides and speaker notes.

### 6:52 PM - 8:26 PM - 1.57 hours

- Prepared the Windows tracing profile and checked tool availability, administrator access, storage, and recording readiness.
- Implemented native Python event markers and clock-correlation support.
- Ran compatibility and marker checks while keeping raw Windows traces outside the public repository.
- Tested the tracing support and documented the distinction between a saved capture and validated timing evidence.
- Implemented and tested the fixed traced workload and native ETL reader using the existing frozen dataset and model binaries.
- Ran separate reference and Windows-traced processes with 540 fresh admission attempts each.
- Reconciled functional outcomes and confirmed zero model calls on rejected messages.

### 9:23 PM - 10:34 PM - 1.18 hours

- Checked all 27 saved native markers, clock alignment, and zero reported event/buffer loss, retaining the private capture for further analysis.
- Reviewed native event metadata and extracted scoped numeric scheduling, process/thread lifetime, I/O, and interrupt evidence.
- Investigated the native/exported context-switch mismatch, corrected the unsupported byte interpretation, and preserved the original failure evidence.
- Reconciled scheduling coverage and disjoint wall-time accounting for all 4,320 traced timing records.
- Examined all eight cases above 100 ms, distinguishing GC overlap, ready-but-not-dispatched delay, reconstruction-stage time, and unresolved residuals.
- Retained the limitations of incomplete schema validation and unisolated tracing overhead instead of attributing every pause to GC or scheduling.

### 11:16 PM - 11:57 - 0.68 hours

- Implemented sanitized OS reporting and privacy checks excluding raw traces, private paths, OS identifiers, and sensitive kernel fields.
- Ran the focused accounting/reporting tests and the full 834-test Python suite.
- Verified artifact hashes and reconciled 2,106 retained observations across 144 groups, including all eight large cases.
- Committed and pushed the numeric evidence with explicit limitations on causal attribution, tracing overhead, and remaining allocation/cache/power effects.
- Committed the reporting implementation and the result evidence

## Thursday, October 8, 2026 - 6.35 hours

### 12:00 AM - 12:43 AM - 0.72 hours

- Updated the results summary and methods documents with the completed GC controls and Windows evidence.
- Preserved the original benchmark results and clarified unresolved causes, privacy boundaries, and remaining requirements..
- Updated the validation slide with the latest 834-test Python result.
- Revised the latency-outlier slide to include completed GC controls and the cleanup costs recorded outside window timers.
- Added the Windows evidence slide with representative GC, scheduling-delay, and reconstruction observations.
- Updated speaker notes to explain the separate diagnostic workload, evidence checks, privacy protections, and unresolved causal limitations.
- Revised the next-steps slide while retaining the original timing table and qualified conclusions.

### 12:48 PM - 1:47 PM - 0.98 hours

- Attended the lab meeting for Amruth’s and Sriram’s presentations.

### 3:42 PM - 4:37 PM - 0.92 hours

- Reviewed Dr. Garcia’s feedback and prioritized stage-level timing, source-aware Tier-2 reporting, and one bounded optimization.
- Implemented stage accounting using the saved benchmark evidence, keeping session establishment separate from recurring-window processing.
- Reconciled all 29,718 timing records and preserved directly measured totals instead of adding stage percentiles.
- Clarified the reconstruction configuration, admission refusals, successful-path latency denominators, and excluded acquisition, network, and durable-storage costs.
- Implemented per-attack and severity reporting that separates pre-tag quality blocks from authenticated detector detections and misses.
- Reconciled all 50,400 planned cases and generated 2,000 shared source-bootstrap draws across 600 held-out source windows.
- Verified unchanged predictions, point estimates, and validation-selected thresholds, then saved the tested implementations and reporting evidence.

### 6:06 PM - 8:02 PM - 1.93 hours

- Identified exact quality-check arithmetic as one shared application-level processing bottleneck.
- Implemented and tested an opt-in dyadic-arithmetic candidate that preserves the reference quality decisions.
- Built the paired benchmark with unchanged frozen inputs, models, thresholds, and timing boundaries.
- Completed four isolated workers across two comparison blocks, retaining 1,800 fresh admission attempts, 15,126 timing records, and 768 sustained same-session windows.
- Confirmed matching paired inputs, predictions, and state signatures, with zero model calls on rejected windows.
- Reviewed the improved logistic/logistic recurring p95 results while retaining the unmet fresh-path and forest-anomaly targets.
- Reported cleanup costs, sustained processing capacity, and resource limitations without changing the default protocol or disabling automatic garbage collection.
- Consolidated the faculty-feedback revisions into the results summary, methods, project specification, XR/SNN design, and paper outline.
- Drafted the paper’s evaluation section and a one-page preliminary-results brief.
- Added requirement-status and claim–evidence–limitation summaries.
- Distinguished the original/default latency results from the separate opt-in optimization and historical partial benchmarks.
- Prepared the scoped release-evidence index and documented remaining reconstruction, credential-control, hardware-access, and authorization requirements.
- Reviewed and saved the documentation without changing historical experiments, models, thresholds, or slides.

### 9:30 PM - 9:47 PM - 0.28 hours

- Audited the pinned local evidence and identified missing shared formal-evidence and environment-validation requirements.
- Checked the installed dependency versions and distinguished the project’s supported Python range from historical environment pins.
- Recorded the observed Windows and Python dependency profile without modifying the working environment.
- Preserved the historical requirements rather than silently replacing them with the observed environment.

### 10:02 PM - 10:21 PM - 0.32 hours

- Checked public wheel availability, downloaded the 36 exact external wheels, and verified their hashes and static dependency closure.

### 10:40 PM - 11:52 PM - 1.20 hours

- Investigated the failed clean-setup preparation and traced the source mismatch to line-ending conversion.
- Recovered the exact pinned source bytes without changing global Git settings or overwriting the failed attempt.
- Built and installed the project offline in a separate environment while preserving the working environment.
- Verified the installed project files, dependency metadata, and recorded source inputs.
- Completed the clean root-discovery validation with 964 passing tests in 54 modules.
- Documented that this scope did not establish all-module coverage, standalone installed-wheel operation, or a complete shared release.
- Packaged the sanitized dependency, setup, source-recovery, and test evidence.
- Checked the artifact hashes, completion records, and privacy exclusions.
- Saved and published the scoped release-readiness checkpoint.
- Kept private environments, local logs, models, historical results, research hours, and slides unchanged.

## Sunday, October 11, 2026 - 0.78 hours

### 11:12 PM - 11:59 PM - 0.78 hours

- Reviewed Will’s updated reconstruction and current-v2 authentication documentation.
- Verified the received compact evidence subsets and exact source snapshots against their recorded hashes.
- Restored four original compatibility documents with byte-preserving line-ending rules.
- Recorded the included and omitted artifacts instead of treating the partial handoff as a complete formal release.
- Prepared an isolated source checkout using the previously validated dependency environment.
- Began explicit root and supplemental-test discovery while preserving the original repository, environments, models, and historical results.

## Monday, October 12, 2026 - 1.97 hours

### 12:06 AM - 12:33 AM - 0.45 hours

- Reviewed the completed root and supplemental validation, confirming 1,035 passing tests across 58 modules with no failures, errors, or skips.
- Reconciled the 964 root cases and 71 supplemental cases without double-counting the earlier validation.
- Recorded the two historical-input modules that were not covered by the passing scope.
- Verified unchanged test inputs and environment metadata, then published the scoped validation evidence.
- Prepared the remaining reconstruction-readiness handoff while keeping historical Tier-1 results separate from current-v2 validation.

### 1:36 AM - 2:40 AM - 1.07 hours

- Reviewed why the historical formal runner pins Python 3.12.4 and distinguished that policy from a demonstrated Python 3.13 incompatibility.
- Verified the original 80-attempt reconstruction smoke fixture and exact historical source inputs without regenerating or publishing private fixture data.
- Ran the unchanged 27-test formal-readiness module under the clean Python 3.13.14 environment.
- Investigated missing Git provenance, Windows path-length problems, and overly strict status checks while preserving every earlier attempt.
- Corrected the diagnostic context without changing the original tests, source policy, or Python-version guard.
- Recorded the corrected result of 24 passes, two failures, and one error; the remaining three cases stopped at the historical version guard.
- Published sanitized partial-diagnostic evidence without claiming full compatibility or rerunning the formal experiment.

### 5:40 PM - 6:07 PM - 0.45 hours

- Updated the Week 7 study status, release scope, evaluation draft, preliminary-results brief, and results summary.
- Distinguished the 1,035-test passing scope from the separate partially passing 27-test diagnostic.
- Clarified the verified compact handoff, omitted raw evidence, and remaining Will/shared requirements.
- Preserved the historical scientific results and checkpoint documents while adding a separate current reporting index.
- Checked report links, artifact hashes, whitespace, and private-content exclusions, then saved and published the reporting pass.
- Updated the research-log narrative with the later Week 6 revisions and Week 7 validation results.
- Preserved every existing dated hours entry byte-for-byte and left the presentation unchanged.

## Tuesday, October 13, 2026 - 3.78 hours

### 2:40 PM - 5:34 PM - 2.90 hours

- Worked in the lab on simplifying and shortening the second project presentation.
- Organized the presentation around the project’s problem, overall approach, recent progress, main findings, and remaining work.
Read and used Dr. Garcia's advice on the presentation format, what it must include, etc.
- Reduced unnecessary technical detail and repeated background so the audience could follow the project without needing every implementation detail.
- Selected the results that best supported the presentation’s main points, including the model comparison, anomaly-detection weaknesses, processing bottlenecks, and faster quality checks.
- Worked with Will to combine his PUF reconstruction and authentication work with my motion-classification, anomaly-detection, and processing-time results.
- Checked that the presentation distinguished completed work from pending evaluation and did not describe synthetic results as real-headset validation.
- Coordinated the division of content with William and checked that both sides of the project were represented.
- Developed presentation diagrams and a color-coded status summary showing tested behavior, missed targets, and remaining work.

### 9:53 PM - 10:46 PM - 0.88 hours

- Added and revised speaker notes to explain the slide content in simpler language and support speaking naturally rather than reading technical descriptions of stuff.
- Reviewed the distinction between identifying a head movement and detecting abnormal sensor data.
- Studied the relationship between PUF credential recovery, session establishment, message authentication, quality checks, and release of accepted data to the models.
- Reviewed how the logistic, forest, and SNN configurations relate to the reported accuracy and processing-time results.
- Reviewed the difference between individual-stage timing and complete processing, including median versus p95 measurements.
- Studied the optional exact-quality arithmetic optimization and how its results differ from the unchanged default implementation.

## Wednesday, October 14, 2026 - 1.12 hours

### 10:35 PM - 11:42 PM - 1.12 hours

- Completed several joint presentation practice runs with William.
- Practiced the speaking order and transitions between the authentication/reconstruction work and the motion-model, anomaly, and timing results.
- Revised speaker notes where explanations were too long, overly technical, or difficult to say naturally.
- Focused on explaining the project in my own words instead of reading directly from the slides.
- Practiced describing what the figures show, what the targets mean, and which conclusions the current evidence supports.
- Reviewed explanations of authentication versus anomaly detection, normal synthetic variation versus added sensor corruption, and the limitations of the laptop measurements.
- Checked that the spoken explanations separated implementation progress, small functional checks, and larger reliability studies.

## Thursday, October 15, 2026 - 1.25 hours

### 12:50 PM - 2:05 PM - 1.25 hours

- Presented our second project update with William during the lab meeting.
- Explained my motion-classification and anomaly-detection results, including the conventional-model comparison, detection and false-alert rates, and remaining orientation-drift weakness.
- Walked through the complete processing-time results, selected processing bottlenecks, and the optional faster quality-check calculations.
- Explained the clean-environment validation and selected-test results while retaining the limits of the shared evidence and pending headset evaluation.
- Presented the project’s remaining priorities and distinguished current software results from future physical-headset and human-motion validation.
- Attended the Zeeshawns presentation during the meeting.

## Friday, October 16, 2026 - 1.67 hours

### 1:15 PM - 1:50 PM - 0.58 hours

- Joined a call with Dr. Garcia’s graduate team to discuss our project’s progress.
- Explained our current work and results and answered questions about the project.
- Discussed areas where the team could help and how their proposed scope would connect with our existing work.

### 2:02 PM - 3:07 PM - 1.08 hours

- Assisted Grace and Colin with testing their two-factor-authentication project using PPG and voice authentication
- Encountered repeated crashes during PPG testing; the PPG component eventually worked during my testing.
- Completed voice training and attempted voice authentication, but it did not successfully authenticate me.
- Wasn't an official user study

## Wednesday, October 21, 2026 - 1.37 hours

### 8:03 PM - 9:25 PM - 1.37 hours

- Reviewed Dr. Garcia's feedback and planned the week's work around validating the faster quality checks and making the results easier to reproduce.
- Discussed the missing original timing archive with Will and reviewed what I could complete without it. Left the historical files and recorded hashes unchanged.
- Reviewed the original fraction calculations and the faster integer calculations, including tests for normal data, malformed data, and values near the acceptance limits.
- Reviewed the university's protocol and consent templates and Dr. Garcia's instructions for one shared protocol covering logger validation and later human-motion collection.

## Thursday, October 22, 2026 - 4.77 hours

### 12:55 PM - 1:45 PM - 0.83 hours

- Attended the weekly lab meeting, Sadman's & Zane's presentation

### 1:45 PM - 2:45 PM - 1.00 hour

- Continued the Week 8 technical work in the lab.
- Expanded the comparison between the original and faster quality checks to cover accepted data, rejected data, and receiver state changes.
- Set up the saved-model comparison without retraining the models or changing the anomaly alert cutoffs.
- Talked with Will about missing evidence and how we are going to reproduce eachother's progress after finishing.

### 3:42 PM - 6:38 PM - 2.93 hours

- Finished the quality-check tests and the controlled comparison using logistic/logistic, logistic/forest, and SNN-32/forest configurations.
- Checked both single-read and three-read session setup. Across 360 controlled sessions, all 180 original-versus-faster pairs and all 180 downstream comparisons across recovery methods matched.
- Checked model inputs, predictions, anomaly decisions, rejection reasons, and state changes. None of the 1,080 rejected control windows reached the models.
- Passed the 73 focused tests and the larger set of 1,085 selected tests. The focused tests are included in that total.
- Recorded the frozen input hashes and saved the results. Updated the Week 8 results summary, optimization decision, and reproduction instructions.
- Kept the faster checks optional and clearly separated the new behavior checks from the earlier timing results. Independent reproduction still needs to be completed.
- Prepared a working Word copy of the shared IRB protocol while preserving the original template. Added the planned logger checks and gentle head-movement procedures in plain language.
- Added the proposed data fields, privacy steps, breaks, and stopping procedures. Marked details needing confirmation, including storage, retention, training, and final study arrangements.
- Updated the IRB preparation checklist and consent starting text. The protocol and consent materials still need review and completion before submission.

## Friday, October 23, 2026 - 0.63 hours

### 5:00 PM - 5:38 PM - 0.63 hours

- Worked on the third presentation using the current project results.
- Prepared slide content for the quality-check comparison, optimization decision, test coverage, and IRB preparation.
- Turned the results into clearer tables and prepared visuals for reproducibility and the two planned Quest study phases.
- Shortened the wording and kept unfinished work clearly marked, including independent reproduction and institutional review.

## Tuesday, October 27, 2026 - 5.02 hours

### 1:36 PM - 4:10 PM - 2.57 hours

- Added a saved trial ledger covering scheduled, attempted, completed, accepted, rejected, skipped and stopped trials.
- Connected the ledger to the Unity controller and added references to saved windows.
- Added a Python checker for missing records, incorrect counts, interrupted files and windows without matching ledger entries.
- Tested ordinary operation and injected write failures. Passed 35 Unity tests and 1,102 selected Python tests, including the 17 ledger tests.
- Saved the evidence, documented the commands and checked that Git checkout preserved the required file hashes.

### 6:41 PM - 9:08 PM - 2.45 hours

- Reviewed Dr. Garcia’s feedback, the university templates and the Quest 3 safety guide.
- Revised the shared protocol and matching consent for logger validation and later motion collection/model evaluation.
- Clarified the visit schedule, movement prompts, trial limits, breaks and readiness checks required before Phase 2.
- Added recruitment and screening scripts, comfort checks, stopping procedures and incident forms.
- Updated the data-handling, privacy, retention, withdrawal and analysis plans.
- Prepared the supporting forms, change log and remaining PI decisions. Left unknown details blank and saved the coordinated packet for review.

## Wednesday, October 28, 2026 - 6.20 hours

### 10:01 AM - 12:36 PM - 2.58 hours

- Added saved source-sample counts, sampling rates, tracking information and gap summaries, including rejected and stopped captures.
- Added checks that reconcile those summaries with the trial ledger and flag missing or inconsistent records.
- Documented the updated results of 50 Unity tests and 1,117 selected Python tests. These are updated totals, not additional tests to add to the earlier totals.
- Prepared and tested the small detector-table reproduction package using saved scores and frozen thresholds. Independent-person reproduction remains pending.
- Wrote the optimization interpretation, historical timing boundaries, research-status table and evidence-correction table.
- Saved the new results, verified file hashes and checkout behavior, and committed and pushed the completed work.

### 2:13 PM - 4:03 PM - 1.83 hours

- Opened the Quest logger project and set up the laptop testing scene.
- Added and connected the head-pose capture, window writer and trial controller components.
- Configured the coded test identifiers, trial counts and recording settings.
- Imported the TextMeshPro resources and created the Start, Skip, Stop and Continue buttons.
- Changed the button labels, connected their actions and checked the EventSystem input setup.
- Tested the controls in Unity Play Mode, including refusing to start while recording was disabled, skipping trials, stopping and continuing between blocks.
- Saved records from two desktop test visits, including rejected and interrupted trials.
- Saved the scene with recording and automatic startup disabled.
- Selected the Meta Quest build profile and added the testing scene to the build.
- Installed the required Android SDK component and completed the first Android ARM64 build, which finished around 4 PM.

### 6:01 PM - 7:48 PM - 1.78 hours

- Passed all 60 Unity tests and verified the final Android build.
- Worked on the remaining Quest setup and prepared a separate headset bench scene.
- Added a tracked camera, visible prompts and recording controls, with recording disabled at startup.
- Prepared automated checks for stopping, pausing, disarming and controller input, along with the Android build commands.
- Updated the shared protocol, consent, supporting forms and PI decision list to version 1.3.
- Added the latest Quest software results while keeping actual headset testing marked as pending.
- Kept the bench-testing setup separate from the proposed study procedures.
- Recorded that I have not completed CITI training and left unverified staff details blank.
- Rechecked the current university templates and preserved the originals.
- Reviewed the Word layout and fixed table breaks, headings and the contents page.
- Packaged the matching documents and updated the checklist of remaining PI decisions.

## Thursday, October 29, 2026 - 2.10 hours

### 12:50 PM - 2:23 PM - 1.55 hours

- Attended the weekly meeting and Yahia's presentation.
- Got help from Sadman and Zeeshawn afterward with setting up Quest Link. Clarified that this approach runs Unity through the connected headset without installing the Android app or needing developer access.

### 8:50 PM - 9:23 PM - 0.55 hours

- Updated the third presentation with this week’s results.
- Created matching figures and simplified the slide wording.
- Wrote speaker notes and reviewed the technical explanations.
- Updated the next steps for Quest testing, CITI training and IRB preparation.

## Monday, November 2, 2026 - 0.65 hours

### 1:02 AM - 1:41 AM - 0.65 hours

- Connected the lab Quest 3 to the laptop and checked the Quest Link and Unity OpenXR setup.
- Opened the logger bench scene. The laptop displayed the controls, but the headset showed a black screen and Unity reported unavailable head tracking.
- Ran the USB test, which reported USB 2 at 369 Mbps and recommended a USB 3 connection.
- Investigated the headset’s Wi-Fi error and unresponsive controls. Pointing highlighted buttons, but trigger presses and the Meta button did not respond, including in the power menu.
- Restarted the headset and removed/reinserted the controller batteries. Neither resolved the selection problem.
- Paused testing with recording disabled. Successful headset logger test is unfinished as I couldn't get the triggers to work.

## Tuesday, November 3, 2026 - 6.07 hours

### 2:31 PM - 5:04 PM - 2.55 hours

- Reviewed the logger’s saved files and identified the missing original source data.
- Documented the planned laptop-based Quest Link acquisition setup.
- Added an offline source-recording candidate that preserves sample values, timestamps and tracking information.
- Checked that reloading the source reproduces processed windows and quality summaries across 20 synthetic seeds.
- Tested rejected/stopped exports, malformed inputs, timestamp problems, file mismatches and overwrite protection.
- Passed 61 Unity tests and 42 focused Python tests, including existing tests.
- Saved artificial example files, file hashes and verification results in the Week 10 results folder.
- Updated the study-status documents and recorded what remains for the second group.
- Organized current documents into week folders and added weekly/topic indexes.
- Cleaned up the main README and added navigation for results, tools and presentations.
- Checked links and confirmed that experiment records, code and research logs were preserved.
- Overall fixed folder structure.

### 5:54 PM - 9:25 PM - 3.52 hours

- Updated the protocol, consent, supporting forms and PI checklist using Dr. Garcia's latest decisions.
- Aligned everything with Quest Link, laptop file storage and VT SharePoint.
- Explained proposed accepted-source retention, rejected/stopped trials and withdrawal handling.
- Updated the data-flow diagram, preserved earlier copies and checked the Word layout.
- Connected optional source recording to the Unity trial controller, leaving it disabled by default.
- Added versioned file headers that clearly state whether original source samples are being saved.
- Linked accepted source files to their processed windows and trial-ledger entries using trial codes, file hashes and receipts.
- Checked that reloading saved source samples reproduces the processed window and quality summary.
- Kept rejected and stopped trials limited to coded outcomes, reasons and quality summaries, without saving their motion samples.
- Added read-only checks for missing files, partial writes, duplicate receipts and files without matching ledger entries.
- Tested failures during window, ledger and source-file writing to check that incomplete records are flagged rather than treated as successful.
- Passed 85 Unity tests and 1,141 selected Python tests, including existing tests.
- Saved synthetic examples, verification results and file hashes in the Week 10 results folder, and updated the technical documentation.

## Wednesday, November 4, 2026 - 3.37 hours

### 4:01 PM - 6:37 PM - 2.60 hours

- Enrolled in Virginia Tech’s Social & Behavioral Research Basic Course.
- Reviewed eight modules covering research ethics, consent, privacy, risk and human-subject protections.
- Completed the required quizzes and passed the course.
- Downloaded the completion certificate and report for Dr. Garcia’s review.

### 10:39 PM - 11:25 PM - 0.77 hours

- Updated the third presentation with the latest logger work and test totals.
- Added a slide explaining source recording, replay checks and handling of rejected or interrupted trials.
- Updated the Quest setup, IRB progress and next steps.
- Prepared matching updated maroon/orange figures and revised speaker notes.

## Thursday, November 5, 2026 - 0.97 hours

### 12:50 PM - 1:48 PM - 0.97 hours

- Participated in the Weekly meeting
- Listened to Amruth's and Warren's presentations

## Tuesday, November 10, 2026 - 4.12 hours

### 2:15 PM - 4:43 PM - 2.47 hours

- Added stopping and disarming when Unity loses focus, without automatically restarting when focus returns.
- Added tests for starting, skipping and stopping visits without live head-pose capture.
- Strengthened source-replay checks to compare retained samples, processed values and quality summaries exactly across 20 synthetic seeds.
- Fixed a test-harness issue and an outdated configuration-file reference. Passed 89 Unity tests, 1,141 selected Python tests and the dependency check.
- Reconciled Will’s completed saved-score reproduction record, preserving its evidence limitations.
- Clarified the laptop timing configurations, execution order and timing boundaries without changing the recorded results.
- Documented the Quest troubleshooting, proposed staff controls and handling of incomplete motion files.
- Saved the results and file hashes and checked preservation of existing evidence.

### 5:26 PM - 7:05 PM - 1.65 hours

- Revised the protocol, consent, supporting materials and changes/PI-decisions document together.
- Distinguished accepted source samples, processed windows, quality/trial records and linked derivatives, with consistent handling rules.
- Explained the source-recording boundary and what the synthetic replay checks reproduce.
- Added restricted handling and proposed PI-directed disposal of partial files containing motion.
- Described proposed staff desktop operation while leaving actual Quest Link validation pending.
- Added SharePoint access, integrity, versioning, deletion and backup checks, leaving unverified arrangements blank.
- Included my existing CITI records and identified the remaining training verification, rehearsals and PI decisions.
- Checked the institutional templates, preserved earlier copies, reviewed all 56 rendered pages, fixed layout/contents details and packaged revision v1.5 for PI review.
- Committed and pushed the completed technical work.

## Wednesday, November 11, 2026 - 0.97 hours

### 9:01 PM - 9:59 PM - 0.97 hours

- Reviewed the presentation against Dr. Garcia’s feedback and the saved project results.
- Prepared revised slide wording and speaker notes to explain the findings, limitations and remaining work more clearly.
- Created matching maroon/orange figures and checked their layout and readability.
- Removed weekly progress framing and identified background material to move to the appendix.
- Prepared the replacement images, editable figures and notes for updating the slideshow.
- Prepared an email to Bruce Buskill requesting a private project SharePoint site, following Warren’s referral. Explained its planned use and requested Dr. Garcia as an owner, with Will and me as members.

## Thursday, December 3, 2026 - 1.37 hours

### 1:04 PM - 1:44 PM - 0.67 hours

- Attended the lab meeting and listened to the research presentations.

### 1:45 PM - 2:27 PM - 0.70 hours

- Started the Quest 3 study application in Protocol Management.
- Used the existing protocol and consent drafts to work through the project information and identify fields that needed confirmation, filled out multiple choice

## Monday, December 7, 2026 - 1.92 hours

### 5:15 PM - 7:10 PM - 1.92 hours

- Reviewed the protocol and supporting documents against the portal’s upload categories and marked missing details to ask Sadman about.
- Made drafts of the recruitment invitation and the forms staff would use to document eligibility, trial outcomes, and visit events.
- Checked where the grant and training information belonged, verified my CITI status, and clarified what the consent and safety rehearsal would cover.

## Tuesday, December 8, 2026 - 3.13 hours

### 1:16 PM - 2:19 PM - 1.05 hours

- Met with Sadman to go through questions about the protocol, consent form, recruitment materials, and study procedures.
- Used his answers to work through recruitment through  the online signup and in-person consent process, and the three-year data retention plan.
- Identified what still needed Dr. Garcia’s input, including funding and who could access participant recordings.

### 5:48 PM - 6:01 PM - 0.22 hours

- Asked Dr. Garcia the questions that I still had after speaking with Sadman, including funding, participant eligibility, staff preparation, and collaborator access.
- Checked the Personnel page in Protocol Management and confirmed that her PI acknowledgment was recorded.

### 9:11 PM - 11:03 PM - 1.87 hours

- Updated the six IRB documents with Sadman’s and Dr. Garcia’s answers. Documented the study’s funding status, consent and withdrawal procedures, and who would handle participant recordings.
- Clarified how we would store coded motion files separately from participant contact and consent records.
- Built the Microsoft Forms signup and tested that people who declined consent or did not meet eligibility requirements would skip the contact and scheduling questions.
- Added the signup link to the relevant documents and kept responses closed pending IRB approval.

## Wednesday, December 9, 2026 - 2.82 hours

### 12:54 PM - 2:32 PM - 1.63 hours

- Planned the presentation with Will and divided the authentication and motion-analysis topics between us.
- Revised all six IRB files after Dr. Garcia confirmed that up to 20 participants should complete the same study procedure. Updated the schedule to allow up to five visits per week.
- Added the $20 Amazon gift card and $400 total budget, and updated the contact information for study and scheduling questions.
- Documented that we would finish the equipment checks before scheduling participants and finalize the recording, processing, and analysis settings before collecting evaluation data. Checked the revised packet for consistency and layout.

### 7:01 PM - 8:12 PM - 1.18 hours

- Built the shared nine-slide deck using Will’s calibration results and the current status of the correlation experiment.
- Prepared figures on the Quest recording workflow, synthetic model results, laptop timing, and participant visit. Wrote speaker notes for a roughly five-minute section each.
- Updated the study slide to show that the IRB application had been submitted and approval was pending. Simplified the slide wording and exported the deck for use in Google Slides.

## Thursday, December 10, 2026 - 3.52 hours

### 10:33 AM - 12:38 PM - 2.08 hours

- Revised my slides and speaker notes and practiced my part of the presentation.
- Practiced explaining each slide, running through it multiple times, tweaking wording on slides / speaker notes again.

### 12:56 PM - 2:22 PM - 1.43 hours

- Presented our presentation during the lab meeting.
- Covered the Quest recording workflow, replay checks, model results, laptop timing, and the proposed 20-participant study.
- Listened to the 4 other presentations

## Monday, December 14, 2026 - 3.14 hours

### 5:30 - 6:48 - 1.30 hours

- Worked through mandatory Virginia Tech employee compliance trainings for my research assistant position.
- Reviewed workplace safety, emergency preparedness and disaster response procedures.
- Covered cybersecurity practices, including phishing prevention, password security and protecting sensitive information.
- Reviewed university anti-discrimination and harassment policies, employee responsibilities and reporting procedures.

### 7:28 PM - 8:54 PM - 1.43 hours

- Troubleshot the replacement Quest 3 controllers after encountering issues with trigger inputs. Used hand tracking to complete Wi-Fi setup and resolved the controller issue by replacing the dead batteries.
- Established a wired connection between the headset and laptop using Meta Horizon Link. Verified USB 3 compatibility and a connection speed of 3.0 Gbps.
- Investigated why Unity was unable to access headset tracking despite successfully establishing a connection.
- Resolved an unknown source restriction through Meta Horizon Link and verified that Unity was receiving live head tracking information.
- Investigated intermittent tracking interruptions and situations where the application interface disappeared from view.
- Identified a rendering issue where the left eye displayed the application correctly while the right eye displayed a gray screen.
- Reproduced the issue using Unity's Both Eyes preview and switched the PC OpenXR rendering mode from Single Pass Instanced to Multi-pass, allowing each eye to render separately.
- Troubleshot an issue where Unity immediately exited Play Mode. Reviewed Meta runtime logs and identified repeated requests to close the previous Unity session.
- Restarted Unity and confirmed that both eyes displayed the application correctly with head tracking available.
- Performed a headset test covering all five movement categories and tested the recording sequence, movement prompts, rest periods, and transition between blocks.
- Reviewed the trial records and confirmed eight accepted recordings, one interrupted trial, and one unattempted trial.
- Verified that all eight accepted recordings contained 120 processed samples across two seconds at 60 Hz.
- Confirmed approximately 72 Hz source sampling, 1,158 valid tracking samples, zero invalid samples, and a maximum sampling gap of 27.2 ms, below our 50 ms threshold.
- Verified all eight saved recordings against their SHA-256 checksums and documented the remaining equipment checks and limitations.
- Kept the development recordings separate from participant evaluation data.

## Tuesday, December 15, 2026 - 0.33 hours

### 3:30 - 3:50 PM - 0.33 hours

- Attended performance review
- Talked with Dr. Garcia on expectations in the future as well as achievements and mistakes