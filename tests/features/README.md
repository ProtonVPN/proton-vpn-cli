# behave, by example

[behave](https://behave.readthedocs.io/) runs tests written as plain-language scenarios (Gherkin). This folder is a
small working example against the `protonvpn` CLI: sign in, sign out, connect.

> **Warning:** the scenarios sign in and out and connect on the machine they run on. Run them on a test machine or
> VM, not on your workstation.

## The files

```
behave.ini                      behave's settings (repo root: run behave from there)
tests/features/
  signin_signout.feature        scenarios: Rule, Background, Scenario Outline, tagged Examples
  connect.feature               scenarios: tags (@plus_user, @free_user, @slow, @skip), Examples tables
  steps/protonvpn_steps.py      step definitions: the Python behind each step line
  environment.py                hooks: before/after the run, each scenario (cleanup, @skip)
  cli_helpers.py                execute_command_with_args(...), get_test_account(...), get_vpn_connections(), ...
```

## How a step line becomes Python

```gherkin
When I execute protonvpn with args "connect --country SE"
```

matches

```python
@when('I execute {command} with args "{args}"')
def step_execute(context, command, args):   # command == 'protonvpn', args == 'connect --country SE'
    context.result = execute_with_args(command, shlex.split(args))   # protonvpn: execute_protonvpn_with_args
```

and the next step reads what this one stored on `context`:

```python
@then("the exit code is {code:d}")      # {code:d}: a number, passed as an int
def step_exit_code(context, code):
    assert context.result.returncode == code
```

A step passes when its function returns, fails when it raises (a failed `assert`). After a failed step, the rest of the
scenario is skipped.

## Checking the output

Every `When` is followed by its exit code, its exact stdout and its exact stderr: `stdout is "..."`, `stdout is:`
with a `"""` block, `stdout is empty`, and the same for stderr. `<name>` in the expected output stands for any text
within one line, for values that change between runs:

```gherkin
When I execute protonvpn with args "connect"
Then the exit code is 0
 And stdout is:
   """
   Connected to <server> in <location>.
   Your new IP address is <ip>.
   """
```

`"""` opens a multi-line text (a docstring), the step reads it as `context.text`. In a Scenario Outline, a `<name>`
that is an Examples column is replaced by the row's value before the step runs, the others stay placeholders.

`and I type "..."` runs protonvpn in a terminal of its own (a pty) and types at its password prompt, as a user does:
the prompt goes to that terminal, so stdout and stderr hold only the CLI's output and are matched exactly.

## Test accounts in steps

`and I type "..."` types the text at the password prompt. `<user_username>` and `<user_password>` stand for the
test account of that user, so no credentials are in the feature files:

```gherkin
When I execute protonvpn with args "signin <plus_user_username>" and I type "<plus_user_password>"
```

An account not set skips the scenario.

## Gherkin in five words

- **Feature**: one `.feature` file, one area of the app.
- **Rule**: a group of scenarios inside a Feature, with its own Background.
- **Background**: steps run before each scenario of its Feature or Rule.
- **Scenario**: one test: Given (start state), When (action), Then (checks). `And` repeats the keyword above.
- **Scenario Outline** + **Examples**: one scenario run once per table row, `<name>` replaced by the row's value.

## Hooks (environment.py)

behave calls functions by name around the run:
`before_all`, `before_feature`, `before_scenario`, `before_step`, and the `after_*` ones. Here they disconnect after
each scenario and sign out at the end, so each scenario starts clean.

## Tags

A tag is a word starting with `@` above a Feature, Rule, Scenario or Examples table. Scenarios inherit the tags of the
Rule and Feature around them. Tags select what runs:

```sh
python3 -m behave --tags=@free_user                   # only the free user's scenarios
python3 -m behave --tags="not @slow"                  # all but the slow ones
python3 -m behave --tags="@plus_user and not @slow"   # combine with and / or / not
python3 -m behave --tags="@free_user or @plus_user"
```

A tag means nothing to behave until code gives it a meaning: `@skip` is skipped because `before_scenario` in
`environment.py` checks for it.

## Running

The accounts come from `tests/features/.env` (gitignored), read by `before_all`. A variable already set in the
environment wins over the file. Not set in either: the scenarios needing that account are skipped.

```sh
# tests/features/.env
FREE_USER_USERNAME=...
FREE_USER_PASSWORD=...
PLUS_USER_USERNAME=...
PLUS_USER_PASSWORD=...
```

```sh
python3 -m behave                                          # everything
python3 -m behave tests/features/connect.feature           # one feature
python3 -m behave tests/features/connect.feature:9         # one scenario, by its line
python3 -m behave -n "Sign out"                            # scenarios whose name contains "Sign out"
python3 -m behave --dry-run                                # check every step has a definition, run nothing
python3 -m behave --stop                                   # stop at the first failure
```

`--dry-run` lists every step as untested. It can also report a Rule holding a Scenario Outline as failed: a behave
1.3 reporting quirk, nothing ran.
