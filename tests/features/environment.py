"""behave hooks: read tests/features/.env, start disconnected, disconnect after each scenario, sign out at the end, skip
@skip scenarios."""

import os
from pathlib import Path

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


def before_all(context):
    load_env_file(ENV_FILE)
    execute_protonvpn_with_args(["disconnect"])


def before_scenario(context, scenario):
    if "skip" in scenario.effective_tags:
        scenario.skip("tagged @skip")


def after_scenario(context, scenario):
    if vpn_connection_is_active():
        execute_protonvpn_with_args(["disconnect"])


def after_all(context):
    execute_protonvpn_with_args(["signout"])
