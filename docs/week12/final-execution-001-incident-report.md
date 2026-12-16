# Final correlated-noise experiment: execution 001 incident report

**Incident date:** December 8, 2026 (EST)  
**Disposition:** Incomplete; ineligible for final scientific analysis.

## 1. Executive Summary

The experiment examines how correlated noise attenuates Majority-3's reconstruction advantage over Single-Read, holding marginal noise variance fixed, with Stored-Provisioned as a downstream control. The approved design comprises 120 simulated devices, 20 groups, six conditions, 50 matched trials and 108,000 attempts [1]. Preparation succeeded; operational blockers were resolved and execution authorized. The supervised launch terminated during the second scientific attempt. No completed final experiment or accepted scientific results exist [2-4].

Evidence does not establish that earlier resource, permission or PowerShell problems caused scientific termination.

## 2. Consolidated Failures and Status

| Incident | Description | Root cause | Resolution or proposed solution | Current status |
| --- | --- | --- | --- | --- |
| Insufficient system commit headroom | Approximately 15.45 GiB available against the 16 GiB admission floor. | Available system commit below the fixed requirement; application-level contribution unestablished. | Headroom restored; later closeout recorded approximately 21.71 GiB. Retain fresh release-bound preflight. | Resolved admission blocker [3]. |
| Incomplete supervisor exit-code documentation | Preparation supervisor's numerical OS exit code was not separately retained. | Capture omitted a separate supervisor code. | Contemporaneous `LASTEXITCODE` check, normal CLI path and supervision evidence satisfied review. | Resolved blocker; historical capture limitation retained [2-3]. |
| Excessive permissions on protected artifacts | Broad inherited grants affected integrity-key files and supporting roots. | Inherited access exceeded private-custody requirements. | Recorded targeted hardening and verification; historical risk personally accepted. | Operationally resolved; historical nonaccess/key secrecy not proven [2-3]. |
| PowerShell ownership and evidence-verification failures | Wrong evidence-directory owner; manifest enumeration failed. | Elevated creation assigned Administrators ownership; PowerShell 5.1 treated an outer array as an entry. | Owner-only nonrecursive correction; read-only verification confirmed 155 manifest entries. | Resolved; original failures preserved [3]. |
| VS Code/extension operational interference | VS Code remained open with the active Codex extension; its sandbox refresh modified repository-root access-control permissions, violating established requirements. | Extension-triggered sandbox setup restored root grants, departing from the previously verified access-control state. | Root permissions corrected; the other 4,274 recorded security descriptors remained unchanged. VS Code was closed to prevent recurrence, per researcher account. | Corrected; future execution requires closure throughout supervision [3]. |
| Access-verification helper defect | Compatibility check falsely failed after root correction. | Zero-valued OWNER RIGHTS entry incorrectly entered the read-rights signature. | In-memory helper correction excluded zero bits; original scripts preserved and access requirements unchanged. | Verification resolved; preserved helper remains defective [3]. |
| Stored-Provisioned execution integrity fault | Second attempt faulted before completion. | Confirmed fixture-identity defect; runtime attribution highly probable, not definitive. | Proposed enrollment-relative comparison and requalification. | Outstanding implementation defect [4-5]. |
| Insufficient fixture-to-production qualification coverage | Bounded demonstrations missed production identity mismatch. | Positive qualification used fixed fixture identities; identity generalization was insufficiently exercised. | Proposed regression qualification across multiple isolated, nonreserved identities. | Outstanding coverage gap [5-6]. |
| Insufficient runtime exception diagnostics | Diagnostics cannot conclusively identify the original failing check. | Generic fault classification and exception replacement suppressed the original exception. | Proposed safe, bounded diagnostic codes without protected payloads. | Outstanding diagnostic defect [4-5]. |

Future execution requires standalone PowerShell terminals, with VS Code and extensions capable of modifying repository permissions closed throughout supervision.

## 3. Scientific Execution Failure

Run `week9-shared-noise-final-v1-20261208-a961869e-01` records **two attempt starts, one Majority-3 completion and one Stored-Provisioned integrity fault**, against **108,000 planned attempts**. Four lifecycle events establish that sequence. The incomplete disposition prohibits automatic resumption; retained evidence shows first-fault termination without resumption or retry. Possible unrecorded work remains uncertain [4].

Preservation succeeded: `backup-verification.json` records **2,259 files across seven artifact trees**, with namespace, length and hash verification and unchanged sources: scientific run, preparation workspace, frozen candidate, preparation review, prepared-artifact review, closeout and disposition. This report relies on that receipt without repeating protected-payload verification [4].

In `_retrieval_outcome()` in `shared_noise_final_nonfinal_integration_v1.py`, stored device/enrollment identities are compared with hardcoded `DEVICE` and `ENROLLMENT` fixture constants instead of current enrollment material. A valid production record can therefore be classified `malformed`. The shared production execution engine compares this classification with the sender's independently determined retrieval status; disagreement triggers `retrieval-outcome-conflict` [5].

Inspected helper/execution files match frozen copies by SHA-256. The defect's location and Stored-Provisioned-specific behavior make it a highly probable originating failure. Definitive attribution remains unavailable: the engine records `integrity` and replaces the exception with `nonfinal-execution-stopped` using `from None` [5].

## 4. Corrective Approach and Re-freezing Plan

The following work is proposed, not completed:

1. Preserve the original frozen candidate, incomplete execution and authorization records unchanged.
2. In a separate development revision, replace fixture-specific comparisons with `enrollment.device_id` and `enrollment.enrollment_id`.
3. Audit remaining fixture-specific dependencies in the shared production path.
4. Qualify targeted regressions using multiple isolated, nonreserved synthetic device/enrollment identities.
5. Improve safe exception diagnostics without exposing protected information or weakening integrity requirements.
6. Qualify the corrected end-to-end path, including checkpoint retention, segment transitions, reconciliation and acceptance.
7. Obtain faculty disposition on the incomplete execution, reserved-stream reuse and replacement execution.
8. Re-freeze under a new candidate identity, renewing affected checks/authorization records and retaining applicable prior review evidence.
9. Launch a separately authorized execution with a fresh run identity and single-use permit, in standalone PowerShell terminals with interfering IDE/extensions closed.

Approved methodology, conditions, allocation, seed policy, endpoints, statistical analysis and stopping rules remain unchanged. Scope excludes architectural expansion, additional approval machinery and repetition of unaffected research.

**Evidence references and limitations.** Paths below are repository-relative unless absolute.

- **[1]** [Scientific specification](../week11/week11-final-correlated-noise-study-specification-v1-proposed.md); [faculty acceptance](preparation-review-2026-12-08/faculty-acceptance.json). Approval is researcher-attributed, without independent correspondence authentication.
- **[2]** [Prepared review](prepared-artifact-review-2026-12-08/PREPARED-ARTIFACT-REVIEW.txt); [execution procedure](final-experiment-execution.md). Earlier blocked/proposed statuses are superseded by later records.
- **[3]** `D:/PUF-SNN-Research-Backup/Prepared-Review-Closeout-20261208-01/`: `review-supplement.json`, `root-acl-targeted-before.json`, `root-acl-targeted-after.json`, `personal-closeout-verification.json`, accepted review, execution release/permit; sibling `Prepared-Review-Disposition-20261208-01/` preserves remediation evidence. Extension causation is recorded; a separate VS Code closure receipt was not located.
- **[4]** `results/week-9/will/shared-noise-final-v1/week9-shared-noise-final-v1-20261208-a961869e-01/bundle/`: `segments/000000/fixture-evidence-journal/` lifecycle events/header and `disposition.json`; execution workspace under `tmp/final-preparation-20261208-a961869e-01/`, `execution-20261208-a961869e-01/control/supervisor-stop.json`; `D:/PUF-SNN-Research-Backup/Incomplete-Execution-20261208-01/backup-verification.json`.
- **[5]** `src/python/puf_snn/experiments/`: `shared_noise_final_nonfinal_integration_v1.py`, `shared_noise_final_execution_v1.py`, `shared_noise_final_production_v1.py`; frozen copies under `tmp/final-operational-closeout/proposed-freeze/members/`.
- **[6]** [Qualification summary](final-experiment-implementation.md); `tests/experiments/test_shared_noise_final_execution_v1.py` and `test_shared_noise_final_nonfinal_integration_v1.py` (source inspection only).
