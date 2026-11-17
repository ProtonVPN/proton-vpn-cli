"""Helpers the steps and hooks share: execute a command (protonvpn, nmcli...), read the test accounts and the VPN
connections."""

import contextlib
import fcntl
import os
import pty
import select
import signal
import subprocess
import termios
import time
from dataclasses import dataclass

# The CLI names its NetworkManager connections "ProtonVPN <server>", e.g. "ProtonVPN SE#10".
VPN_CONNECTION_PREFIX = "ProtonVPN"
PASSWORD_PROMPT = b"Password:"
TIMEOUT = 60


def execute_command_with_args(command: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    """Execute `<command> <args>`, return its exit code, stdout and stderr.

    In a session of its own, without a terminal: a prompt reads an empty stdin and fails instead of waiting for the
    terminal behave runs in.
    """
    return subprocess.run([command, *args], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          start_new_session=True, timeout=TIMEOUT, check=False)


def execute_protonvpn_with_args(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Execute `protonvpn <args>`, return its exit code, stdout and stderr."""
    return execute_command_with_args("protonvpn", args)


def execute_protonvpn_with_args_and_password(args: list[str], password: str) -> subprocess.CompletedProcess[str]:
    """Execute `protonvpn <args>` and type password at its password prompt, return its exit code, stdout and stderr.

    protonvpn gets a terminal of its own (a pty), as when a user types: the prompt goes to that terminal, so stdout and
    stderr hold only the CLI's output. A command that exits without prompting gets nothing typed.
    """
    command = ["protonvpn", *args]
    terminal, command_terminal = pty.openpty()
    try:
        process = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            start_new_session=True, pass_fds=(command_terminal,),
            preexec_fn=lambda: fcntl.ioctl(command_terminal, termios.TIOCSCTTY, 0),  # noqa: PLW1509 behave: one thread
        )
        os.close(command_terminal)
        try:
            if _wait_for_password_prompt(terminal, process):
                os.write(terminal, f"{password}\n".encode())
            stdout, stderr = process.communicate(timeout=TIMEOUT)
        except BaseException:
            # Don't leave protonvpn running (half-connected, at a prompt) for the next scenarios.
            with contextlib.suppress(ProcessLookupError):  # already gone
                os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            raise
    finally:
        os.close(terminal)
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def _wait_for_password_prompt(terminal: int, process: subprocess.Popen[str]) -> bool:
    """Read the terminal until it shows PASSWORD_PROMPT: True; False if the process exits first."""
    shown = b""
    deadline = time.monotonic() + TIMEOUT
    while PASSWORD_PROMPT not in shown:
        if process.poll() is not None:
            return False
        if time.monotonic() > deadline:
            process.kill()
            raise TimeoutError(f"No {PASSWORD_PROMPT.decode()!r} prompt in {TIMEOUT}s, the terminal shows {shown!r}")
        if select.select([terminal], [], [], 0.1)[0]:
            try:
                shown += os.read(terminal, 1024)
            except OSError:
                return False
    return True


@dataclass(frozen=True)
class TestAccount:
    user: str
    username: str
    password: str


def get_test_account(user: str) -> TestAccount | None:
    """Return the test account of user (free_user, plus_user...) from <USER>_USERNAME and <USER>_PASSWORD
    (FREE_USER_USERNAME...), None if either is not set."""
    username = os.getenv(f"{user.upper()}_USERNAME")
    password = os.getenv(f"{user.upper()}_PASSWORD")
    if not username or not password:
        return None
    return TestAccount(user, username, password)


def get_vpn_connections() -> list[str]:
    """Return the names of the active Proton VPN connections in NetworkManager."""
    result = execute_command_with_args("nmcli", ["-t", "-f", "NAME", "connection", "show", "--active"])
    assert result.returncode == 0, f"nmcli exit code {result.returncode}: {result.stderr}"
    names = result.stdout.splitlines()
    return [name for name in names if name.startswith(VPN_CONNECTION_PREFIX)]


def vpn_connection_is_active() -> bool:
    return bool(get_vpn_connections())
