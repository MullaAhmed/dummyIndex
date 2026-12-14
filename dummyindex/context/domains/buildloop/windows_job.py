"""A Windows Job Object around a check's process tree.

``taskkill /T`` follows parent links, so it misses a grandchild whose parent has
exited. A job keeps every descendant.
"""

from __future__ import annotations

import ctypes
import subprocess
from ctypes import c_int, c_int64, c_size_t, c_uint32, c_uint64, c_void_p

# No BREAKAWAY_OK: MSYS bash leaves any job that allows it.
_KILL_ON_JOB_CLOSE = 0x2000
_EXTENDED_LIMIT_INFORMATION = 9


class _BasicLimits(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", c_int64),
        ("PerJobUserTimeLimit", c_int64),
        ("LimitFlags", c_uint32),
        ("MinimumWorkingSetSize", c_size_t),
        ("MaximumWorkingSetSize", c_size_t),
        ("ActiveProcessLimit", c_uint32),
        ("Affinity", c_size_t),
        ("PriorityClass", c_uint32),
        ("SchedulingClass", c_uint32),
    ]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _BasicLimits),
        ("IoInfo", c_uint64 * 6),
        ("ProcessMemoryLimit", c_size_t),
        ("JobMemoryLimit", c_size_t),
        ("PeakProcessMemoryUsed", c_size_t),
        ("PeakJobMemoryUsed", c_size_t),
    ]


def _kernel32() -> ctypes.CDLL:
    api = ctypes.WinDLL("kernel32")
    for name, restype, argtypes in (
        ("CreateJobObjectW", c_void_p, (c_void_p, c_void_p)),
        ("SetInformationJobObject", c_int, (c_void_p, c_int, c_void_p, c_uint32)),
        ("AssignProcessToJobObject", c_int, (c_void_p, c_void_p)),
        ("TerminateJobObject", c_int, (c_void_p, c_uint32)),
        ("CloseHandle", c_int, (c_void_p,)),
    ):
        function = getattr(api, name)
        function.restype, function.argtypes = restype, argtypes
    return api


class ProcessJob:
    def __init__(self, api: ctypes.CDLL, handle: int) -> None:
        self._api = api
        self._handle = handle

    @classmethod
    def around(cls, proc: subprocess.Popen) -> ProcessJob | None:
        """``None`` when Windows refuses, for example under a restrictive job."""
        api = _kernel32()
        handle = api.CreateJobObjectW(None, None)
        if not handle:
            return None
        job = cls(api, handle)
        if job._limit(_KILL_ON_JOB_CLOSE) and api.AssignProcessToJobObject(
            handle, int(proc._handle)
        ):
            return job
        job.close()
        return None

    def terminate(self) -> None:
        self._api.TerminateJobObject(self._handle, 1)

    def close(self) -> None:
        """Release the job. Processes that a finished check left running stay."""
        self._limit(0)
        self._api.CloseHandle(self._handle)

    def _limit(self, flags: int) -> bool:
        limits = _ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = flags
        return bool(
            self._api.SetInformationJobObject(
                self._handle,
                _EXTENDED_LIMIT_INFORMATION,
                ctypes.byref(limits),
                ctypes.sizeof(limits),
            )
        )
