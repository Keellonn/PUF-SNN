"""Final-only bounded serialization and single-use authorization contracts.

Standard library only. Importing this module performs no scientific operation.
Nonfinal readers retain their original ceilings. Limits are provisional until
complete-envelope characterization and researcher review of the measured report.
"""
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path

# Smallest 16-MiB quanta leaving >=8 MiB over the measured complete artificial
# envelopes (including reporting). Actual reviewed encodings must still fit.
RUN_LIMIT = 224 * 1024**2
RECEIPT_LIMIT = 112 * 1024**2
CONTROL_LIMIT = 4 * 1024**2
VERSION = "shared-noise-final-release-candidate-v1"
TRUSTED_VERSION = "shared-noise-final-trusted-researcher-v2-proposed"
GATES = ("scientific-adoption", "secondary-reporting", "calibration-provenance-disposition",
         "calibration-full-audit", "researcher-selection-acknowledgment", "windows-durability",
         "incremental-detection-timing", "resources", "access-qualification", "independent-review",
         "qualification-18", "qualification-180", "guarded-regressions", "source-runtime-freeze")


def require(value, code):
    if not value:
        raise ValueError(code)


def chunks(value):
    for part in json.JSONEncoder(sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                 allow_nan=False).iterencode(value):
        yield part.encode("ascii")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(value):
    result = sha256()
    for part in chunks(value):
        result.update(part)
    return result.hexdigest()


def mac(key, value, domain=VERSION):
    require(type(key) is bytes and len(key) == 32, "32-byte-trust-key-required")
    result = hmac.new(key, domain.encode("ascii")+b"\0", sha256)
    for part in chunks(value):
        result.update(part)
    return result.hexdigest()


def envelope(body, key):
    return dict(body=body, content_sha256=digest(body), mac=mac(key, body))


def authenticate(value, key):
    require(type(value) is dict and set(value) == {"body", "content_sha256", "mac"}, "closed-envelope-required")
    require(type(value["mac"]) is str and type(value["content_sha256"]) is str
            and hmac.compare_digest(value["content_sha256"], digest(value["body"]))
            and hmac.compare_digest(value["mac"], mac(key, value["body"])), "authenticated-envelope-required")
    return value["body"]


def verify_authority(value, public_blob):
    """Windows CNG RSA/SHA256 verification; workers receive PUBLIC material only.

    The private review/authorization key never enters this adapter. Blob bytes
    and their fingerprint must be delivered by an independent trusted channel.
    Receipt HMAC keys remain separate, verifier-controlled custody material.
    """
    if public_blob is None:
        return verify_researcher(value)
    import ctypes
    from ctypes import wintypes
    import struct
    require(os.name == "nt" and type(public_blob) is bytes and 24 <= len(public_blob) <= 4096,
            "independently-delivered-cng-public-key-required")
    magic, bits, exponent, modulus, prime1, prime2 = struct.unpack_from("<6I", public_blob)
    require(magic == 0x31415352 and bits in (3072, 4096) and modulus == bits//8 and exponent == 3
            and prime1 == prime2 == 0 and len(public_blob) == 24+exponent+modulus
            and public_blob[24:27] == b"\x01\x00\x01", "reviewed-rsa-public-key-required")
    require(type(value) is dict and set(value) == {"body", "content_sha256", "signature"}
            and value["content_sha256"] == digest(value["body"]), "signed-authority-envelope-required")
    signature = bytes.fromhex(value["signature"])
    require(len(signature) == modulus, "rsa-signature-size-conflict")
    api = ctypes.WinDLL("bcrypt", use_last_error=True)
    handle = ctypes.c_void_p
    api.BCryptOpenAlgorithmProvider.argtypes = [ctypes.POINTER(handle), wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
    api.BCryptImportKeyPair.argtypes = [handle, handle, wintypes.LPCWSTR, ctypes.POINTER(handle), ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG]
    api.BCryptVerifySignature.argtypes = [handle, ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG,
                                         ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG]
    api.BCryptDestroyKey.argtypes = [handle]
    api.BCryptCloseAlgorithmProvider.argtypes = [handle, wintypes.ULONG]
    algorithm, key = handle(), handle()
    class Padding(ctypes.Structure):
        _fields_ = [("algorithm", wintypes.LPCWSTR)]
    try:
        require(api.BCryptOpenAlgorithmProvider(ctypes.byref(algorithm), "RSA", None, 0) == 0, "cng-rsa-unavailable")
        blob = ctypes.create_string_buffer(public_blob)
        require(api.BCryptImportKeyPair(algorithm, None, "RSAPUBLICBLOB", ctypes.byref(key), blob, len(public_blob), 0) == 0,
                "cng-public-key-import-refused")
        hashed = ctypes.create_string_buffer(bytes.fromhex(value["content_sha256"]))
        signed = ctypes.create_string_buffer(signature)
        padding = Padding("SHA256")
        require(api.BCryptVerifySignature(key, ctypes.byref(padding), hashed, 32, signed, len(signature), 2) == 0,
                "independent-authority-signature-required")
    finally:
        if key:
            api.BCryptDestroyKey(key)
        if algorithm:
            api.BCryptCloseAlgorithmProvider(algorithm, 0)
    return value["body"]


def researcher_record(body, researcher, recorded_at):
    """Integrity record, NOT a signature or evidence of independent approval."""
    payload = dict(body=body, researcher=researcher, recorded_at=recorded_at,
                   trust_policy=TRUSTED_VERSION)
    value = dict(payload, content_sha256=digest(payload))
    verify_researcher(value)
    return value


def verify_researcher(value):
    require(type(value) is dict and set(value) == {"body", "researcher", "recorded_at", "trust_policy", "content_sha256"},
            "closed-trusted-researcher-record-required")
    require(value["trust_policy"] == TRUSTED_VERSION and value["body"]["version"] == TRUSTED_VERSION
            and type(value["researcher"]) is str and bool(value["researcher"].strip())
            and datetime.fromisoformat(value["recorded_at"]).tzinfo is not None,
            "named-dated-versioned-researcher-decision-required")
    require(value["content_sha256"] == digest({k:v for k,v in value.items() if k != "content_sha256"}),
            "researcher-record-integrity-conflict")
    return value["body"]


def parse(raw, limit):
    require(type(raw) is bytes and 0 < len(raw) <= limit, "bounded-input-required")
    def unique(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate-json-key")
            result[k] = v
        return result
    value = json.loads(raw, object_pairs_hook=unique,
                       parse_constant=lambda _: require(False, "nonfinite-json"))
    # Reject overflowed finite-looking JSON numbers without a second full buffer.
    for _ in chunks(value):
        pass
    return value


def read(path, limit):
    path = Path(path)
    require(not any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)), "linked-input-ancestor")
    require(not path.is_symlink() and not path.is_junction()
            and not path.with_name(path.name+".pending").exists(), "unsafe-or-interrupted-input")
    before = path.stat()
    require(0 < before.st_size <= limit and before.st_nlink == 1, "bounded-file-required")
    with path.open("rb") as stream:
        raw = stream.read(limit+1)
    after = path.stat()
    require((before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            == (after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            and len(raw) == before.st_size, "input-changed-during-read")
    return parse(raw, limit)


def write_new(path, value):
    """File-synced, no-replace publication; interrupted pending stays evidence."""
    path = Path(path)
    pending = path.with_name(path.name+".pending")
    with pending.open("xb") as stream:
        for part in chunks(value):
            stream.write(part)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(pending, path)
    pending.unlink()


def verified_release(path, key):
    release = verify_authority(read(path, CONTROL_LIMIT), key)
    require(set(release) == {"version", "binding", "gates", "roles", "paths", "access", "records"}
            and release["version"] == (TRUSTED_VERSION if key is None else VERSION), "reviewed-release-required")
    require(release["binding"]["release_context_sha256"] == digest({k:release[k] for k in ("gates", "roles", "paths", "access", "records")}),
            "authorization-dispositions-and-access-binding-required")
    require(set(release["gates"]) == set(GATES), "complete-release-gates-required")
    for name in GATES:
        gate = release["gates"][name]
        require(set(gate) == {"record", "sha256"} and gate["record"] in release["records"], "gate-record-required")
        record = release["records"][gate["record"]]
        location = Path(record)
        require(not location.is_symlink() and not location.is_junction() and location.stat().st_nlink == 1
                and 0 < location.stat().st_size <= CONTROL_LIMIT, "bounded-decision-record-required")
        require(sha256(location.read_bytes()).hexdigest() == gate["sha256"], "release-decision-bytes-conflict")
        if key is None:
            decision = read(location, CONTROL_LIMIT)
            require(decision.get("status") == "accepted" and bool(decision.get("accepted_by", "").strip())
                    and datetime.fromisoformat(decision["accepted_at"]).tzinfo is not None
                    and name in decision.get("accepted_gates", []), "genuine-recorded-gate-decision-required")
    if key is None:
        validate_operator(release)
        saved_calibration(read(release["records"][release["gates"]["researcher-selection-acknowledgment"]["record"]], CONTROL_LIMIT))
    return release


def saved_calibration(decision):
    """Check retained receipt/acknowledgment identities, without replaying calibration."""
    bound = {}
    for name in ("acknowledgment", "audit"):
        record = decision[name]
        value = read(record["path"], CONTROL_LIMIT)
        require(sha256(Path(record["path"]).read_bytes()).hexdigest() == record["sha256"], "saved-calibration-binding-conflict")
        bound[name] = value
    ack, audit = bound["acknowledgment"], bound["audit"]
    require(ack["attestation_kind"] == "recorded-researcher-attestation" and ack["fixture_only"] is False
            and ack["selected_sigma"] == .15 and ack["result_status"] == "qualifying-operating-point"
            and bool(ack["acknowledged_by"].strip()) and datetime.fromisoformat(ack["acknowledged_at"]).tzinfo is not None,
            "completed-calibration-acknowledgment-required")
    require(audit["status"] == "PASS" and audit["computational_reproduction"] == "exact saved scientific outputs using authenticated frozen implementation"
            and audit["evidence_and_authorization_unchanged"] is True and audit["final_execution_enabled"] is False,
            "completed-compatible-calibration-audit-required")
    for name in ("source_id", "analysis_sha256", "selection_sha256", "manifest_sha256", "completion_marker_sha256"):
        require(ack[name] == audit[name], "calibration-audit-acknowledgment-identity-conflict")
    for prefix, root in (("protected", "evidence_directory"), ("authorization", "authorization_root")):
        before, after = (audit[prefix+"_hashes_"+suffix] for suffix in ("before", "after"))
        require(before == after, "saved-calibration-preservation-conflict")
        base = Path(audit[root])
        for name, expected in after.items():
            path = base/name
            require(path.resolve().is_relative_to(base.resolve()) and not any(p.is_symlink() or p.is_junction() for p in (path,*path.parents))
                    and path.stat().st_nlink == 1 and sha256(path.read_bytes()).hexdigest() == expected,
                    "saved-calibration-evidence-changed")
    return ack


def validate_operator(release):
    require(release["access"] == dict(trust_policy=TRUSTED_VERSION, operator_sid=release["roles"]["supervisor"])
            and set(release["roles"]) == {"supervisor", "setup", "writer", "retainer", "pass-1", "pass-2", "acceptance"}
            and len(set(release["roles"].values())) == 1, "one-declared-real-operator-required")


def consume(permit_path, key, *, binding, action, ledger, now=None):
    """Week 9 pattern: irreversible exclusive claim BEFORE authorized work.

    The ledger belongs to the authorization custodian, never inside a new output.
    This function verifies a separately issued permit; it never issues one.
    """
    permit = verify_authority(read(permit_path, CONTROL_LIMIT), key)
    return _claim_permit(permit, binding=binding, action=action, ledger=ledger, now=now,
                         version=TRUSTED_VERSION if key is None else VERSION)


def _claim_permit(permit, *, binding, action, ledger, now=None, version=VERSION):
    require(set(permit) == {"version", "authorization_id", "action", "binding", "not_before", "expires"}
            and permit["version"] == version and permit["action"] == action
            and permit["binding"] == binding, "single-use-authorization-binding-conflict")
    identity = permit["authorization_id"]
    require(type(identity) is str and len(identity) == 64
            and all(c in "0123456789abcdef" for c in identity), "authorization-id-required")
    now = now or datetime.now(timezone.utc)
    low, high = (datetime.fromisoformat(permit[k]) for k in ("not_before", "expires"))
    require(low.tzinfo is not None and high.tzinfo is not None and low <= now < high, "live-authorization-required")
    ledger = Path(ledger)
    require(ledger.is_dir() and not ledger.is_symlink() and not ledger.is_junction(), "protected-consumption-ledger-required")
    target = ledger / (identity+".json")
    write_new(target, dict(version=version, permit_sha256=digest(permit), action=action,
                           binding_sha256=digest(binding), consumed_at=now.isoformat(), automatic_reuse=False))
    return permit


def validate_receipt(body):
    required = {"version", "pass_id", "verifier_pid", "process_instance", "binding", "observation",
                "retained_anchor_head", "counts", "population", "population_sha256", "record_hashes",
                "device_records", "estimands", "resources", "work", "reporting"}
    require(type(body) is dict and set(body) == required and body["version"] == VERSION+":receipt"
            and body["pass_id"] in ("pass-1", "pass-2"), "final-receipt-contract")
    require(len(body["population"]) == len(body["record_hashes"]) == 108000
            and len(body["device_records"]) == 120 and body["counts"] == dict(
                devices=120, blocks=36000, attempts=108000, final_allocation_checked=True), "final-receipt-allocation")
    require(body["work"] == dict(protocol_attempts=108000, source_readings=144000, replay_decodes=72000,
            enrollment_check_decodes=120, reference_regenerations=120, helper_regenerations=120), "final-receipt-work")
    require(digest(body["population"]) == body["population_sha256"], "receipt-population-identity")
    seen = set()
    require(type(body["record_hashes"]) is dict, "receipt-record-hash-map")
    for i, row in enumerate(body["population"]):
        identity = row["policy_attempt_id"]
        require(type(identity) is str and len(identity) == 64 and all(c in "0123456789abcdef" for c in identity)
                and identity not in seen and type(row["execution_index"]) is int and row["execution_index"] == i
                and row["execution_status"] == "completed"
                and row["fault_code"] is None and identity in body["record_hashes"], "receipt-exact-population-order")
        require(row["config_sha256"] == body["binding"]["configuration_id"] and row["plan_sha256"] == body["binding"]["plan_id"],
                "receipt-planning-identity-conflict")
        value = body["record_hashes"][identity]
        require(type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value), "receipt-record-digest")
        seen.add(identity)
    return body


def load_receipt(path, key):
    return validate_receipt(authenticate(read(path, RECEIPT_LIMIT), key))


def compare_receipts(first, second):
    validate_receipt(first)
    validate_receipt(second)
    require((first["pass_id"], second["pass_id"]) == ("pass-1", "pass-2")
            and first["verifier_pid"] != second["verifier_pid"]
            and first["process_instance"] != second["process_instance"], "two-complete-processes-required")
    for name in ("binding", "observation", "retained_anchor_head", "counts", "population", "population_sha256",
                 "record_hashes", "device_records", "estimands", "work", "reporting"):
        require(first[name] == second[name], "two-complete-receipts-conflict")
