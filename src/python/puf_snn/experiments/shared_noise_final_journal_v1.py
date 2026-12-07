"""Distinct final journal identity/path contract over the existing transitions.

Original fixture constructors, limits and path restrictions remain unchanged.
These public data types convey identities only; authorization is owned by the
reviewed release adapter, never by a journal header or a Python type.
"""
from dataclasses import asdict, dataclass
from functools import cached_property
from pathlib import Path
import re
from types import MappingProxyType

from . import shared_noise_final_evidence_v1 as ev
from . import shared_noise_final_plan_v1 as plan
from . import shared_noise_final_reconciliation_v1 as recon
from .shared_noise_final_contracts_v1 import VERSION


@dataclass(frozen=True)
class FinalJournalContext:
    experiment_id: str
    experiment_version: str
    source_version: str
    source_id: str
    config_sha256: str
    plan_sha256: str
    run_id: str

    def __post_init__(self):
        ev.check(self.experiment_id == self.experiment_version == plan.VERSION and self.source_version == VERSION
                 and re.fullmatch(re.escape(plan.VERSION)+r"-[a-z0-9][a-z0-9-]{0,63}", self.run_id),
                 "final-context-identity-required")
        ev.check(all(ev._hash(v) for v in (self.source_id, self.config_sha256, self.plan_sha256)), "final-context-digests")


@dataclass(frozen=True)
class FinalPlannedAttempt(ev.PlannedFixture):
    def __post_init__(self):
        ev.check(all(ev._hash(v) for v in (self.policy_attempt_id, self.binding_sha256, self.trial_id)), "final-attempt-digests")
        ev.check(type(self.execution_index) is int and 0 <= self.execution_index < 108000
                 and re.fullmatch(r"w9f-p0(?:0[0-9]|1[0-9])", self.population_id)
                 and re.fullmatch(re.escape(self.population_id)+r"-d0[0-5]", self.device_id)
                 and self.enrollment_id == self.device_id+"-enroll-v1" and self.policy in plan.POLICIES,
                 "final-device-allocation-identity")

    @classmethod
    def from_planned(cls, planned):
        ev.check(type(planned) is recon.PlannedAttempt, "validated-final-binding-required")
        obj = planned.to_dict()
        b, a = obj["block"], obj["attempt"]
        ev.check(b["noise_identity"]["master_seed"] == 2026102811
                 and b["noise_identity"]["noise_domain_id"].startswith(plan.VERSION+":")
                 and b["trial_id"] == a["trial_id"] == plan.trial_id(b)
                 and a["policy_attempt_id"] == plan.attempt_id(b, a["policy"]), "final-attempt-phase-binding")
        return cls(a["policy_attempt_id"], a["execution_index"], planned.digest, b["trial_id"],
                   b["population_id"], b["device_id"], b["enrollment_id"], a["policy"])


def checked_path(root, directory):
    root, target = Path(root).absolute(), Path(directory).absolute()
    base = plan.ROOT / "results/week-9/will/shared-noise-final-v1"
    ev.check(root.parent.name == "segments" and root.name.isdigit() and len(root.name) == 6
             and root.parent.parent.name == "bundle" and root.parent.parent.parent.parent == base
             and re.fullmatch(re.escape(plan.VERSION)+r"-[a-z0-9][a-z0-9-]{0,63}", root.parent.parent.parent.name)
             and target.parent == root and target.name in ("fixture-evidence-records", "fixture-evidence-journal"),
             "exact-final-journal-namespace-required")
    for path in (target, *target.parents):
        ev.check(not path.is_symlink() and not path.is_junction() and path.name.rstrip(" .") == path.name
                 and ":" not in path.name and ".." not in path.parts, "unsafe-final-journal-path")
    return target


def header(context, attempts, mode):
    ev.check(type(context) is FinalJournalContext and 0 < len(attempts) <= 512
             and all(type(a) is FinalPlannedAttempt for a in attempts)
             and [a.execution_index for a in attempts] == list(range(len(attempts)))
             and len({a.policy_attempt_id for a in attempts}) == len(attempts)
             and mode == "windows-file-sync-v1", "bounded-final-journal-contract")
    obj = dict(schema_version=ev.VERSION+":header", fixture_only=False, context=asdict(context),
               attempts=[asdict(a) for a in attempts], durability_mode=mode, power_loss_safety_established=False)
    obj["journal_id"] = ev.digest(obj)
    return obj


def parse_header(raw):
    obj = ev._json(raw)
    ev.check(set(obj) == {"schema_version", "fixture_only", "context", "attempts", "durability_mode",
                          "power_loss_safety_established", "journal_id"}, "final-header-fields")
    expected = header(FinalJournalContext(**obj["context"]),
                      tuple(FinalPlannedAttempt(**a) for a in obj["attempts"]), obj["durability_mode"])
    ev.check(ev.canonical(expected) == raw, "final-header-identity")
    return obj


class FinalInspection(ev.Inspection):
    @cached_property
    def _metadata(self):
        obj = parse_header(self.header)
        return MappingProxyType(dict(journal_id=obj["journal_id"], context=FinalJournalContext(**obj["context"]),
            attempts=MappingProxyType({a["policy_attempt_id"]: ev.canonical(a) for a in obj["attempts"]})))


def inspect(root, directory):
    return ev._inspect_directory(checked_path(root, directory), parse_header, FinalInspection)


class FinalJournal(ev.FixtureJournal):
    context_type = FinalJournalContext
    planned_type = FinalPlannedAttempt
    path_check = staticmethod(checked_path)
    header_builder = staticmethod(header)
    header_parser = staticmethod(parse_header)
    inspector = staticmethod(inspect)
