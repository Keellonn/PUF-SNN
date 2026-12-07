"""Task 14's explicit regression selection, retained outside ignored tmp/.

--list performs no project imports; --run executes only the named selection.
Never use unittest discovery or add the inherited final PlanTests class here.
This is a trusted development-process guard, not hostile-code containment.
"""

import argparse
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


NAMES = (
    "test_shared_noise_final_production_v1", "test_shared_noise_final_execution_v1",
    "test_shared_noise_final_evidence_v1", "test_shared_noise_final_controller_v1",
    "test_shared_noise_final_incremental_guard_v1", "test_shared_noise_final_nonfinal_integration_v1",
    "test_shared_noise_final_reconciliation_v1", "test_shared_noise_final_measurement_v1",
    "test_shared_noise_final_plan_v1.ConfigTests", "test_shared_noise_final_analysis_v1",
    "test_three_arm_auth_v1.PlanningTests", "test_three_arm_auth_v1.RuntimeTests",
    "test_shared_noise_calibration_authorization_v2", "test_pipeline_v2",
    "test_stored_credential_pipeline", "test_majority3_pipeline",
    "auth.test_credential_verifier", "auth.test_credential_admission", "auth.test_session",
    "auth.test_verifier", "auth.test_protocol_rejection", "auth.test_lifecycle_audit",
    "auth.test_classifier_integration", "auth.test_finalization", "auth.test_binary_window",
    "test_profile_desktop_final_readiness_v1",
    "test_shared_noise_windows_ops_v1", "test_shared_noise_windows_execution_v1",
    "test_shared_noise_checkpoint_candidate_v1", "test_shared_noise_final_reporting_v1",
    "test_shared_noise_final_candidate_contracts_v1", "test_characterize_shared_noise_resources_v1",
    "test_shared_noise_final_candidate_wiring_v1",
)


@contextmanager
def nonreserved_guard(*, regression=False):
    """Shared boundary installed before test loading or nonfinal tool imports.

    Standalone qualification admits no statistical RNG at all. Only the fixed
    regression selection may use its established synthetic bootstrap seeds.
    No guard is a boundary against hostile Python or arbitrary monkeypatching.
    """
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root / p) for p in ("src/python", "tests/experiments", "tests", "tests/tools")]
    from puf_snn.experiments import shared_noise_final_plan_v1 as planning
    from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
    from puf_snn.experiments import correlated_noise_v1 as noise

    def forbidden(*args, **kwargs):
        # KeyboardInterrupt escapes unittest's ordinary test-error handling and
        # stops immediately. Never print potentially protected call arguments.
        raise KeyboardInterrupt("reserved-operation-boundary")

    original_seed = noise.derive_seed
    def nonreserved_seed(identity, *args, **kwargs):
        if (identity.master_seed == 2026102811 or identity.population_id.startswith("w9f-")
                or identity.device_id.startswith("w9f-")
                or identity.noise_domain_id.startswith(planning.VERSION + ":")):
            forbidden()
        if not regression and (identity.master_seed != 86753091
                or (identity.population_id, identity.device_id) != ("fixture-integration-group", "fixture-integration-device")
                or not identity.noise_domain_id.startswith("fixture-nonfinal-integration-v1:")):
            forbidden()
        return original_seed(identity, *args, **kwargs)

    # Only fixture seeds used by this fixed statistical selection are admitted.
    # The final seed-derivation entry is independently disabled below.
    original_random = analysis.Random
    def fixture_bootstrap_random(seed):
        if not regression or type(seed) is not int or seed not in (2, 37, 41, 73, 919, 2718):
            forbidden()
        return original_random(seed)

    with ExitStack() as guards:
        for name in ("Random", "compile_plan", "study_seed", "_identity", "_enrollment"):
            guards.enter_context(patch.object(planning, name, side_effect=forbidden))
        guards.enter_context(patch.object(noise, "derive_seed", side_effect=nonreserved_seed))
        guards.enter_context(patch.object(analysis, "Random", side_effect=fixture_bootstrap_random))
        if not regression:
            guards.enter_context(patch.object(planning.StudyConfig, "load", side_effect=forbidden))
            for name in ("analyze_final", "bootstrap"):
                guards.enter_context(patch.object(analysis, name, side_effect=forbidden))
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true")
    action.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if args.list:
        print(json.dumps(NAMES, indent=2))
        return 0
    try:
        with nonreserved_guard(regression=True):
            # Unlike the temporary runner, guards cover test loading as well.
            suite = unittest.defaultTestLoader.loadTestsFromNames(NAMES)
            result = unittest.TextTestRunner(verbosity=2, failfast=True).run(suite)
        return 0 if result.wasSuccessful() else 1
    except KeyboardInterrupt:
        print("guarded-regressions-stopped; preserve logs and inspect before any further command", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
