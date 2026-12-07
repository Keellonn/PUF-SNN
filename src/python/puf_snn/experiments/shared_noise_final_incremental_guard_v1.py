"""Opt-in incremental ownership of ONE live Task 8 fixture writer; not a runner.

Task 9 stays unchanged. This module writes exactly its existing journal/events
and artificial record digests. It never plans, reads a PUF, decodes, authenticates,
loads the final config or draws randomness. start()/complete()/fault() expose the
same narrow barriers for a future nonfinal controller; no scientific callback is
implemented here. A guard cannot reopen a directory or resume a stopped writer.

Integrity boundary (same trusted-code/single-filesystem-owner assumption as Task
8): an indexed private snapshot plus PID/thread/handle ownership, lease file ID,
header metadata, current tail bytes and native namespace-change notifications.
Notifications detect unexpected creates/removes/renames BETWEEN owned appends;
they are acknowledged only after an unchanged Task 8 publication returns. The
trusted publisher must exclusively own that interval. Hostile concurrent writers,
malicious Python, forged/reset OS state and check/use races are NOT contained.
Unsupported namespace monitoring fails closed; directory timestamps are not used
as a substitute for change notification or an authenticated checkpoint.

An in-place rewrite of an older event need not change the namespace/current tail.
checkpoint() therefore always reopens and inspects ALL history and compares every
file digest against locally retained accepted bytes. finish() requires full planned
coverage and that check both before and after normal journal close. Neither local
state nor those independent read passes authenticate a custodian or historical
execution. Until finish succeeds, only individual artificial completions exist.
No completion marker or final-analysis handoff is produced. Windows remains
fixture-process-only; none of the original fsync/link/unlink barriers is skipped.
"""

import ctypes
from dataclasses import asdict
from hashlib import sha256
import os
import stat
import struct
import sys
from threading import Lock, get_ident

from . import shared_noise_final_controller_v1 as controller
from . import shared_noise_final_evidence_v1 as evidence
from .shared_noise_final_reconciliation_v1 import expected_operations

VERSION = "shared-noise-final-incremental-guard-v1"
_CLAIM = Lock()


class GuardError(ValueError):
    """Fixed public stopping diagnostic; no callback or OS exception text."""


def _check(ok, code):
    if not ok:
        raise GuardError(code)


def _file_identity(path):
    info = path.lstat()
    _check(stat.S_ISREG(info.st_mode) and not path.is_symlink() and not path.is_junction()
           and info.st_nlink == 1, "unsafe-guard-file")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


class _NamespaceWatch:
    """Bounded native namespace invalidation, never a historical-content audit.

    Windows FindFirstChangeNotification; Linux inotify. Only local filesystems
    supporting the native API are candidates. Every successful publication must
    actually generate notification; failures/overflow stop, with no scan fallback.
    Native Linux support is not desktop durability qualification.
    """

    def __init__(self, path):
        self.handle = None
        if os.name == "nt":
            from ctypes import wintypes
            self.api = ctypes.WinDLL("kernel32", use_last_error=True)
            self.api.FindFirstChangeNotificationW.argtypes = [wintypes.LPCWSTR, wintypes.BOOL, wintypes.DWORD]
            self.api.FindFirstChangeNotificationW.restype = wintypes.HANDLE
            for name in ("FindNextChangeNotification", "FindCloseChangeNotification"):
                getattr(self.api, name).argtypes = [wintypes.HANDLE]
                getattr(self.api, name).restype = wintypes.BOOL
            self.api.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            self.api.WaitForSingleObject.restype = wintypes.DWORD
            handle = self.api.FindFirstChangeNotificationW(str(path), False, 0x3)
            _check(handle not in (None, ctypes.c_void_p(-1).value), "namespace-monitor-unavailable")
            self.handle = handle
        elif sys.platform.startswith("linux"):
            self.api = ctypes.CDLL(None, use_errno=True)
            self.api.inotify_init1.argtypes = [ctypes.c_int]
            self.api.inotify_add_watch.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
            fd = self.api.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
            _check(fd >= 0, "namespace-monitor-unavailable")
            mask = 0x100 | 0x200 | 0x40 | 0x80 | 0x400 | 0x800
            if self.api.inotify_add_watch(fd, os.fsencode(path), mask) < 0:
                os.close(fd)
                raise GuardError("namespace-monitor-unavailable")
            self.handle = fd
        else:
            raise GuardError("namespace-monitor-unavailable")

    def changed(self):
        _check(self.handle is not None, "namespace-monitor-closed")
        if os.name == "nt":
            result = self.api.WaitForSingleObject(self.handle, 0)
            _check(result in (0, 258), "namespace-monitor-failed")
            return result == 0
        try:
            raw = os.read(self.handle, 65536)
        except BlockingIOError:
            return False
        _check(bool(raw), "namespace-monitor-failed")
        offset = 0
        while offset < len(raw):
            _check(offset + 16 <= len(raw), "namespace-monitor-failed")
            _, mask, _, length = struct.unpack_from("iIII", raw, offset)
            _check(not mask & (0x400 | 0x800 | 0x2000 | 0x4000 | 0x8000), "namespace-monitor-invalidated")
            offset += 16 + length
            _check(offset <= len(raw), "namespace-monitor-failed")
        return True

    def quiet(self):
        _check(not self.changed(), "unexpected-journal-publication")

    def accept_publication(self):
        # Only called for this guard's returned publication, with one trusted
        # publisher. Bounded drain also handles Windows coalesced notifications.
        _check(self.changed(), "namespace-monitor-missed-publication")
        for _ in range(8):
            if os.name == "nt":
                _check(self.api.FindNextChangeNotification(self.handle), "namespace-monitor-failed")
            if not self.changed():
                return
        raise GuardError("namespace-monitor-event-cap")

    def close(self):
        handle, self.handle = self.handle, None
        if handle is not None:
            if os.name == "nt":
                self.api.FindCloseChangeNotification(handle)
            else:
                os.close(handle)


class IncrementalGuard:
    """One live writer, immutable supplied schedule, no retry/reopen/replacement.

    Construction does one complete inspection and exact comparison with the live
    writer. A completed prefix from the SAME still-live writer is acceptable;
    unresolved starts, faults, closed/poisoned handles and repeat ownership are not.
    Every rejected operation permanently stops this guard. Caller closes the
    original journal after failure; close() never removes uncertain evidence.
    """

    def __init__(self, journal, context, attempts):
        self.journal, self.stopped, self.finished = journal, True, False
        self._watch, self._lease_fd = None, None
        from .shared_noise_final_journal_v1 import FinalJournal
        _check(type(journal) in (evidence.FixtureJournal, FinalJournal), "active-fixture-writer-required")
        with _CLAIM:
            _check(not hasattr(journal, "_incremental_guard_owner"), "writer-already-claimed")
            journal._incremental_guard_owner = self
        try:
            _check(not journal.closed and not journal.poisoned, "writer-closed-or-poisoned")
            _check(type(context) is journal.context_type and type(attempts) is tuple
                   and all(type(a) is journal.planned_type for a in attempts),
                   "immutable-fixture-schedule-required")
            self._context = journal.context_type(**asdict(context))
            self._planned = tuple(journal.planned_type(**asdict(a)) for a in attempts)
            self._by_id = {a.policy_attempt_id: a for a in self._planned}
            self._directory = journal.path_check(journal.root, journal.directory)
            self._root, self._io, self._mode = journal.root, journal.io, journal.io.mode
            self._owner = os.getpid(), get_ident()
            self._watch = _NamespaceWatch(self._directory)
            found = journal.inspector(journal.root, self._directory)
            _check(found.issues == ("unclean-or-active-writer",)
                   and not found.unresolved_started and not found.faulted,
                   "fixture-journal-requires-disposition")
            self._header_raw = found.header
            self._header = journal.header_parser(found.header)
            _check(type(self._io) is evidence.Durability and self._mode == self._header["durability_mode"],
                   "writer-location-or-durability-conflict")
            _check(self._header["context"] == asdict(self._context)
                   and self._header["attempts"] == [asdict(a) for a in self._planned], "schedule-context-conflict")
            _check(evidence.canonical(journal.header) == found.header, "writer-header-conflict")
            self._states, self._operations = {}, {}
            for event in map(evidence._json, found.events):
                self._states[event["policy_attempt_id"]] = event["to_state"]
                self._operations[event["policy_attempt_id"]] = event["operations"]
            _check(journal.attempts == {a["policy_attempt_id"]: a for a in self._header["attempts"]}
                   and journal.states == self._states and journal.operations == self._operations,
                   "writer-history-conflict")
            self._sequence, self._previous = len(found.events), found.head_sha256
            self._last = found.events[-1] if found.events else None
            self._next, self._active = len(self._states), None
            self._hashes = {n: h for n, h in found.file_hashes if n != "writer.lock"}
            self._refs = journal.header, journal.attempts, journal.states, journal.operations
            info = self._directory.lstat()
            self._directory_id = info.st_dev, info.st_ino
            self._header_id = _file_identity(self._directory / "journal.json")
            self._lease_id = _file_identity(self._directory / "writer.lock")
            self._lease_fd = os.open(self._directory / "writer.lock", os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            self.stopped = False
            self._live()
        except BaseException:
            self.close()
            raise

    def _stop(self, *, poison=True):
        self.stopped = True
        if poison:
            self.journal.poisoned = True
        if self._watch is not None:
            self._watch.close()
        if self._lease_fd is not None:
            os.close(self._lease_fd)
            self._lease_fd = None

    def close(self):
        """Abandon this guard; no continuation or clean completion is inferred."""
        if not self.finished:
            self._stop()

    def _live(self):
        j = self.journal
        _check(not self.stopped and not j.closed and not j.poisoned, "writer-closed-or-poisoned")
        _check(self._owner == (os.getpid(), get_ident()) and j._incremental_guard_owner is self,
               "writer-ownership-conflict")
        _check(j.directory == self._directory and j.root == self._root and j.io is self._io
               and j.io.mode == self._mode, "writer-location-or-durability-conflict")
        self._watch.quiet()
        info = self._directory.lstat()
        _check(stat.S_ISDIR(info.st_mode) and not self._directory.is_symlink()
               and not self._directory.is_junction() and (info.st_dev, info.st_ino) == self._directory_id,
               "journal-directory-conflict")
        _check(_file_identity(self._directory / "journal.json") == self._header_id, "header-file-conflict")
        _check(_file_identity(self._directory / "writer.lock") == self._lease_id,
               "writer-lease-conflict")
        held = os.fstat(self._lease_fd)
        _check((held.st_dev, held.st_ino, held.st_size, held.st_mtime_ns) == self._lease_id,
               "writer-lease-conflict")
        _check(evidence._read(self._directory / "writer.lock", evidence.MAX_EVENT) == b"fixture-writer-active",
               "writer-lease-conflict")
        _check(all(actual is expected for actual, expected in zip(
            (j.header, j.attempts, j.states, j.operations), self._refs)), "writer-state-replaced")
        _check(len(j.header) == len(self._header) and len(j.header["attempts"]) == len(self._planned)
               and all(j.header[k] == v for k, v in self._header.items() if k != "attempts"),
               "writer-header-conflict")
        _check(j.sequence == self._sequence and j.previous == self._previous and j.last_raw == self._last
               and len(j.states) == len(self._states) and len(j.operations) == len(self._operations)
               and len(j.attempts) == len(self._planned), "writer-history-conflict")
        if self._sequence:
            _check(evidence._read(self._directory / f"{self._sequence:012d}.event.json", evidence.MAX_EVENT)
                   == self._last, "current-tail-conflict")
            identity = evidence._json(self._last)["policy_attempt_id"]
            _check(j.states.get(identity) == self._states[identity]
                   and j.operations.get(identity) == self._operations[identity], "writer-history-conflict")
        for sequence in (self._sequence + 1, self._sequence + 2):
            path = self._directory / f"{sequence:012d}.event.json"
            _check(not os.path.lexists(path) and not os.path.lexists(str(path) + ".pending"),
                   "conflicting-event-index")

    def validate_next(self, context, attempt):
        """Bounded pre-execution checks; no enumeration or historical parse."""
        try:
            self._live()
            _check(type(context) is self.journal.context_type and
                   self.journal.context_type(**asdict(context)) == self._context, "fixture-context-conflict")
            _check(type(attempt) is self.journal.planned_type, "planned-fixture-required")
            checked = self.journal.planned_type(**asdict(attempt))
            _check(self._active is None and self._next < len(self._planned), "fixture-already-invoked")
            _check(self._by_id.get(checked.policy_attempt_id) == checked == self._planned[self._next],
                   "fixture-attempt-or-order-conflict")
            identity = checked.policy_attempt_id
            _check(self.journal.attempts.get(identity) == asdict(checked)
                   and self.journal.header["attempts"][self._next] == asdict(checked)
                   and identity not in self.journal.states and identity not in self.journal.operations,
                   "writer-attempt-conflict")
        except BaseException:
            self._stop()
            raise

    def _append(self, attempt, event_type, **metadata):
        try:
            phase = {"started": "start", "completed": "completion", "fault": "fault"}[event_type]
            raw = controller._append(self.journal, attempt.policy_attempt_id, event_type,
                f"fixture-{phase}-publication-uncertain", **metadata)
            event = evidence._json(raw)
            evidence._transition(event, self._header, self._states, self._operations,
                                 self._previous, self._sequence + 1)
            self._sequence, self._previous, self._last = event["sequence"], event["event_sha256"], raw
            _check(self.journal.sequence == self._sequence and self.journal.previous == self._previous
                   and self.journal.last_raw == raw, "writer-history-conflict")
            self._hashes[f"{self._sequence:012d}.event.json"] = sha256(raw).hexdigest()
            self._watch.accept_publication()
            return raw
        except BaseException:
            self._stop()
            raise

    def start(self, context, attempt):
        self.validate_next(context, attempt)
        raw = self._append(attempt, "started")
        self._active = self._planned[self._next]
        return raw

    def _terminal(self, attempt, event_type, **metadata):
        try:
            self._live()
            _check(type(attempt) is self.journal.planned_type and attempt == self._active,
                   "active-attempt-required")
            raw = self._append(attempt, event_type, **metadata)
            self._active = None
            self._next += 1
            if event_type == "fault":
                self._stop(poison=False)
            return raw
        except BaseException:
            self._stop()
            raise

    def complete(self, attempt, *, operations, record_sha256):
        return self._terminal(attempt, "completed", operations=operations, record_sha256=record_sha256)

    def fault(self, attempt, *, fault_code, operations=None):
        return self._terminal(attempt, "fault", fault_code=fault_code, operations=operations)

    def _compare_full(self, found, *, closed=False):
        _check(found.issues == (() if closed else ("unclean-or-active-writer",))
               and not found.unresolved_started and not found.faulted, "full-inspection-failed")
        _check(found.header == self._header_raw and len(found.events) == self._sequence
               and found.head_sha256 == self._previous and
               {n: h for n, h in found.file_hashes if n != "writer.lock"} == self._hashes,
               "historical-prefix-conflict")
        _check(evidence.canonical(self.journal.header) == self._header_raw
               and self.journal.states == self._states and self.journal.operations == self._operations,
               "writer-history-conflict")

    def checkpoint(self):
        """Mandatory comprehensive prefix comparison; LOCAL consistency only."""
        try:
            self._live()
            _check(self._active is None, "unresolved-start")
            found = self.journal.inspector(self._root, self._directory)
            self._compare_full(found)
            self._watch.quiet()
            return found
        except BaseException:
            self._stop()
            raise

    def finish(self):
        """Full coverage + full read passes around close; no scientific receipt."""
        try:
            _check(self._next == len(self._planned) and self._active is None, "fixture-scope-incomplete")
            self.checkpoint()
            self._watch.close()
            os.close(self._lease_fd)
            self._lease_fd = None
            self.journal.close()
            found = self.journal.inspector(self._root, self._directory)
            self._compare_full(found, closed=True)
            _check(not found.planned_unstarted, "fixture-scope-incomplete")
            self.finished = self.stopped = True
            return found
        except BaseException:
            self._stop()
            raise


def execute_fixture(guard, context, attempt, callback):
    """Task 9's exact artificial contract behind the incremental start barrier."""
    _check(type(guard) is IncrementalGuard, "incremental-guard-required")
    if not callable(callback):
        guard.close()
        raise GuardError("artificial-callback-required")
    started = guard.start(context, attempt)
    try:
        result = callback()
    except BaseException as error:
        code = ("resource" if isinstance(error, MemoryError) else
                "numerical_comparison" if isinstance(error, ArithmeticError) else
                "infrastructure" if isinstance(error, Exception) else "operator_stop")
        guard.fault(attempt, fault_code=code)
        if isinstance(error, Exception):
            raise controller.ControllerError("artificial-callback-failed") from None
        raise
    try:
        _check(type(result) is controller.ArtificialResult and type(result.value) is int
               and 0 <= result.value <= 65535, "invalid-artificial-result")
        raw = evidence.canonical(dict(schema_version=controller.VERSION + ":artificial-record",
            fixture_only=True, journal_id=guard.journal.header["journal_id"], planned=asdict(attempt),
            artificial_value=result.value, operation_accounting="fixture-declaration-only"))
    except BaseException as error:
        guard.fault(attempt, fault_code="integrity" if isinstance(error, Exception) else "operator_stop")
        if isinstance(error, Exception):
            raise controller.ControllerError("invalid-artificial-result") from None
        raise
    completed = guard.complete(attempt, operations=expected_operations(attempt.policy), record_sha256=sha256(raw).hexdigest())
    return controller.CompletedFixture(guard.journal.header["journal_id"], attempt.policy_attempt_id,
        attempt.execution_index, evidence._json(started)["event_sha256"], evidence._json(completed)["event_sha256"])
