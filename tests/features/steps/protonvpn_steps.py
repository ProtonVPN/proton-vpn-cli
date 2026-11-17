"""Steps of the feature files: execute a command (protonvpn, nmcli...), check its exit code and output.

Expected stdout and stderr are matched exactly, trailing whitespace of each line aside. A <name> in it stands for any
text within one line: a server name, a location, an IP address.

<user_username> and <user_password> (<plus_user_username>, <free_user_password>...) are the test account's, from
<USER>_USERNAME and <USER>_PASSWORD in the environment or tests/features/.env: in the args and the typed text of an
execute step, and in expected output.
"""

import re
import shlex
import subprocess

import parse
from behave import given, register_type, then, when
from cli_helpers import (
    execute_command_with_args,
    execute_protonvpn_with_args,
    execute_protonvpn_with_args_and_password,
    get_test_account,
    vpn_connection_is_active,
)

ACCOUNT_PLACEHOLDER = re.compile(r"<([a-z]+_user)_(username|password)>")


@parse.with_pattern(r'[^"]*')
def quoted(text: str) -> str:
    return text


@parse.with_pattern(r"[a-z][a-z0-9_-]*")
def command(text: str) -> str:
    return text


register_type(Quoted=quoted, Command=command)


def skip_without_account(context, user: str) -> None:
    context.scenario.skip(f"no {user}: {user.upper()}_USERNAME and {user.upper()}_PASSWORD not set")


def replace_account_placeholders(context, text: str) -> str | None:
    """Return text with its <user_username> and <user_password> replaced; an account not set: skip the scenario,
    return None."""
    missing = []

    def credential(match: re.Match[str]) -> str:
        account = get_test_account(match.group(1))
        if account is None:
            missing.append(match.group(1))
            return match.group(0)
        return getattr(account, match.group(2))

    replaced = ACCOUNT_PLACEHOLDER.sub(credential, text)
    if missing:
        skip_without_account(context, missing[0])
        return None
    return replaced


def normalized(output: str) -> str:
    return "\n".join(line.rstrip() for line in output.strip().splitlines())


def expected_regex(text: str) -> str:
    parts = re.split(r"<\w+>", normalized(text))
    return r"[^\n]+?".join(re.escape(part) for part in parts)


def assert_output(context, result, stream: str, expected: str, whole: bool = True) -> None:
    """Assert that the stream (stdout, stderr) of result is expected, or contains it if not whole; an account not set:
    skip the scenario."""
    if (expected := replace_account_placeholders(context, expected)) is None:
        return
    actual = normalized(getattr(result, stream))
    match = (re.fullmatch if whole else re.search)(expected_regex(expected), actual)
    assert match, (
        f"{stream} {'is not' if whole else 'does not contain'}:\n{normalized(expected)}\nbut is:\n{actual}\n"
        f"stdout: {result.stdout!r}\nstderr: {result.stderr!r}"
    )


def execute_with_args(command: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    """Execute command with args, protonvpn through execute_protonvpn_with_args."""
    if command == "protonvpn":
        return execute_protonvpn_with_args(args)
    return execute_command_with_args(command, args)


@given("I am signed out")
def step_signed_out(context):
    if execute_protonvpn_with_args(["info"]).stdout.strip() == "Account: 'None'":
        return
    execute_protonvpn_with_args(["signout"])
    info = execute_protonvpn_with_args(["info"])
    assert info.stdout.strip() == "Account: 'None'", f"Still signed in after signout: {info.stdout}{info.stderr}"


@given('I am signed in as "{user:Quoted}"')
def step_signed_in(context, user):
    account = get_test_account(user)
    if account is None:
        skip_without_account(context, user)
        return
    info = execute_protonvpn_with_args(["info"]).stdout.strip()
    if info == f"Account: '{account.username}'":
        return
    if info != "Account: 'None'":
        execute_protonvpn_with_args(["signout"])
    result = execute_protonvpn_with_args_and_password(["signin", account.username], account.password)
    assert result.returncode == 0, f"Sign in as {user} failed: {result.stdout}{result.stderr}"


@given("I am connected")
def step_connected(context):
    if vpn_connection_is_active():
        return
    result = execute_protonvpn_with_args(["connect"])
    assert result.returncode == 0 and vpn_connection_is_active(), (
        f"protonvpn connect failed ({result.returncode}): {result.stdout}{result.stderr}"
    )


@when('I execute {command:Command} with args "{args:Quoted}"')
def step_execute(context, command, args):
    if (args := replace_account_placeholders(context, args)) is not None:
        context.result = execute_with_args(command, shlex.split(args))


@when('I execute protonvpn with args "{args:Quoted}" and I type "{password:Quoted}"')
def step_execute_protonvpn_and_type(context, args, password):
    args = replace_account_placeholders(context, args)
    password = replace_account_placeholders(context, password)
    if args is not None and password is not None:
        context.result = execute_protonvpn_with_args_and_password(shlex.split(args), password)


@then("the exit code is {code:d}")
def step_exit_code(context, code):
    result = context.result
    assert result.returncode == code, (
        f"Exit code {result.returncode}, not {code}\nstdout: {result.stdout}\nstderr: {result.stderr}"
    )


@then('stdout is "{text:Quoted}"')
def step_stdout_is(context, text):
    assert_output(context, context.result, "stdout", text)


@then("stdout is:")
def step_stdout_is_text(context):
    assert_output(context, context.result, "stdout", context.text)


@then('stderr is "{text:Quoted}"')
def step_stderr_is(context, text):
    assert_output(context, context.result, "stderr", text)


@then("stderr is:")
def step_stderr_is_text(context):
    assert_output(context, context.result, "stderr", context.text)


@then("stdout is empty")
def step_stdout_empty(context):
    assert context.result.stdout == "", f"stdout is not empty: {context.result.stdout!r}"


@then("stderr is empty")
def step_stderr_empty(context):
    assert context.result.stderr == "", f"stderr is not empty: {context.result.stderr!r}"


def execute_successfully(context, command: str, args: str):
    """Execute command with args (account placeholders replaced), assert exit code 0, return the result; an account
    not set: skip the scenario, return None."""
    if (args := replace_account_placeholders(context, args)) is None:
        return None
    result = execute_with_args(command, shlex.split(args))
    assert result.returncode == 0, f"{command} {args} exit code {result.returncode}: {result.stdout}{result.stderr}"
    return result


@then('{command:Command} with args "{args:Quoted}" stdout is "{text:Quoted}"')
def step_command_stdout_is(context, command, args, text):
    if (result := execute_successfully(context, command, args)) is not None:
        assert_output(context, result, "stdout", text)


@then('{command:Command} with args "{args:Quoted}" stdout contains "{text:Quoted}"')
def step_command_stdout_contains(context, command, args, text):
    if (result := execute_successfully(context, command, args)) is not None:
        assert_output(context, result, "stdout", text, whole=False)


@then('{command:Command} with args "{args:Quoted}" stdout does not contain "{text:Quoted}"')
def step_command_stdout_does_not_contain(context, command, args, text):
    result = execute_successfully(context, command, args)
    if result is not None and (text := replace_account_placeholders(context, text)) is not None:
        actual = normalized(result.stdout)
        assert not re.search(expected_regex(text), actual), f"stdout contains:\n{text}\nin:\n{actual}"
