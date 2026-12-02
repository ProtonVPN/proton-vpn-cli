"""behave hooks: read tests/features/.env, start disconnected, disconnect after each scenario, sign out at the end, skip
@skip scenarios. With a machines plugin installed (entry point group behave.machines, e.g. gluon): each scenario on a
machine it leases into context.vm, reset after it."""

import os
from importlib.metadata import entry_points
from pathlib import Path

import cli_helpers
from cli_helpers import execute_protonvpn_with_args, vpn_connection_is_active

ENV_FILE = Path(__file__).resolve().parent / ".env"


def load_env_file(path: Path) -> None:
    """KEY=VALUE lines into os.environ, a variable already set wins. Blank lines, # comments and a missing file are
    skipped, quotes around a value dropped."""
    if not path.exists():
        return
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (part.strip() for part in line.removeprefix("export ").split("=", 1))
        if len(value) > 1 and value[0] in "'\"" and value[-1] == value[0]:
            value = value[1:-1]
        os.environ.setdefault(key, value)


def load_machines_plugin():
    """The installed machines plugin, None if there is none.

    A plugin's package declares a module in the behave.machines entry point group, e.g. gluon's pyproject.toml:
    [project.entry-points."behave.machines"] gluon = "gluon.behave". Installing the package registers that module, and
    its functions (before_all, before_scenario, before_step) are behave hooks this file calls.
    """
    return next((ep.load() for ep in entry_points(group="behave.machines")), None)


def before_all(context):
    load_env_file(ENV_FILE)
    context.machines = load_machines_plugin()
    if context.machines:
        context.machines.before_all(context)
    else:  # a plugin's machines start clean
        execute_protonvpn_with_args(["disconnect"])


def before_scenario(context, scenario):
    if "skip" in scenario.effective_tags:
        scenario.skip("tagged @skip")
    elif context.machines:
        context.machines.before_scenario(context, scenario)
    cli_helpers.machine = getattr(context, "vm", None)


def before_step(context, step):
    if context.machines:
        context.machines.before_step(context, step)


def after_scenario(context, scenario):
    if context.machines is None and vpn_connection_is_active():  # a plugin's machines are reset when given back
        execute_protonvpn_with_args(["disconnect"])


def after_all(context):
    if context.machines is None:
        execute_protonvpn_with_args(["signout"])
