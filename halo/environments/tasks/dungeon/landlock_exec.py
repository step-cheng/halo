"""Run a command under Landlock, the kernel's unprivileged access control: ``landlock_exec.py DIR -- bash main.sh``.
It and its children read and run the system folders and each ``--read PATH`` given before ``--``
(``landlock_exec.py DIR --read PATH -- ...``), read and write only DIR and /dev/shm, open no TCP connection
(binding stays: pytest-rerunfailures binds 127.0.0.1) and signal no process outside their tree; UDP is not covered.
The rules cannot be lifted once applied. Needs Landlock ABI 6 (Linux 6.12, or RHEL 9's backport).
"""

import ctypes
import os
import sys

# The same numbers on every architecture: Landlock came after the syscall tables were unified.
SYS_CREATE_RULESET, SYS_ADD_RULE, SYS_RESTRICT_SELF = 444, 445, 446
CREATE_RULESET_VERSION = 1
RULE_PATH_BENEATH = 1
PR_SET_NO_NEW_PRIVS = 38
REQUIRED_ABI = 6  # 4 adds TCP rules, 6 adds the signal and abstract-socket scopes

FS = {
    name: 1 << bit
    for bit, name in enumerate(
        (
            "execute",
            "write_file",
            "read_file",
            "read_dir",
            "remove_dir",
            "remove_file",
            "make_char",
            "make_dir",
            "make_reg",
            "make_sock",
            "make_fifo",
            "make_block",
            "make_sym",
            "refer",
            "truncate",
            "ioctl_dev",
        )
    )
}
ALL_FS = sum(FS.values())
FILE_ONLY = FS["execute"] | FS["write_file"] | FS["read_file"] | FS["truncate"] | FS["ioctl_dev"]
READ = FS["execute"] | FS["read_file"] | FS["read_dir"]
NET_CONNECT_TCP = 2
SCOPE_ABSTRACT_UNIX_SOCKET, SCOPE_SIGNAL = 1, 2

SYSTEM = ("/usr", "/bin", "/sbin", "/lib", "/lib64", "/etc", "/opt", "/proc", "/sys")
DEVICES = ("/dev/null", "/dev/zero", "/dev/urandom", "/dev/random", "/dev/tty")
# multiprocessing keeps its semaphores here (tools/eval.py --workers); shared by every episode of one eval.
SHARED_MEMORY = "/dev/shm"


class RulesetAttr(ctypes.Structure):
    _fields_ = [
        ("handled_access_fs", ctypes.c_uint64),
        ("handled_access_net", ctypes.c_uint64),
        ("scoped", ctypes.c_uint64),
    ]


class PathBeneathAttr(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]


_LIBC = ctypes.CDLL(None, use_errno=True)


def abi_version() -> int:
    """The kernel's Landlock ABI, or a negative number where Landlock is off."""
    return _LIBC.syscall(SYS_CREATE_RULESET, None, 0, CREATE_RULESET_VERSION)


def _check(result: int, what: str) -> int:
    if result < 0:
        errno = ctypes.get_errno()
        raise OSError(errno, f"{what}: {os.strerror(errno)}")
    return result


def confine(workdir: str, read: tuple[str, ...] = ()) -> None:
    """Apply the rules to this process, and so to whatever it runs next; ``read`` are extra read-only folders."""
    abi = abi_version()
    if abi < REQUIRED_ABI:
        raise SystemExit(f"landlock_exec: this kernel's Landlock ABI is {abi}; these rules need {REQUIRED_ABI}")
    attr = RulesetAttr(ALL_FS, NET_CONNECT_TCP, SCOPE_ABSTRACT_UNIX_SOCKET | SCOPE_SIGNAL)
    ruleset = _check(_LIBC.syscall(SYS_CREATE_RULESET, ctypes.byref(attr), ctypes.sizeof(attr), 0), "create_ruleset")

    def allow(path: str, access: int) -> None:
        try:
            fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        except FileNotFoundError:
            return
        try:
            if not os.path.isdir(path):
                access &= FILE_ONLY
            rule = PathBeneathAttr(access, fd)
            _check(_LIBC.syscall(SYS_ADD_RULE, ruleset, RULE_PATH_BENEATH, ctypes.byref(rule), 0), f"add_rule {path}")
        finally:
            os.close(fd)

    for path in (*SYSTEM, *read):
        allow(path, READ)
    for path in DEVICES:
        allow(path, FS["read_file"] | FS["write_file"] | FS["ioctl_dev"])
    allow(SHARED_MEMORY, READ | FS["write_file"] | FS["make_reg"] | FS["remove_file"] | FS["truncate"])
    allow(workdir, ALL_FS)
    _check(_LIBC.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0), "no_new_privs")
    _check(_LIBC.syscall(SYS_RESTRICT_SELF, ruleset, 0), "restrict_self")
    os.close(ruleset)


def main(argv: list[str]) -> None:
    if "--" not in argv:
        raise SystemExit(__doc__)
    split = argv.index("--")
    options, command = argv[:split], argv[split + 1 :]
    if len(options) % 2 != 1 or not command or any(flag != "--read" for flag in options[1::2]):
        raise SystemExit(__doc__)
    workdir, read = options[0], tuple(os.path.realpath(path) for path in options[2::2])
    if not os.path.isdir(workdir):
        raise SystemExit(f"landlock_exec: {workdir!r} is not a folder")
    confine(os.path.realpath(workdir), read)
    os.execvp(command[0], command)


if __name__ == "__main__":
    main(sys.argv[1:])
