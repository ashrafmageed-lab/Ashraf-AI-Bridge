# Local Worker — Bootstrap 0.1

This is the first implementation step: a **read-only queue observer**.

## What it does

- Polls GitHub Issues in the pinned private repository.
- Looks only for the `bridge:queued` label.
- Parses exactly one fenced JSON task envelope.
- Validates protocol version, UUID, timestamps, task type, workspace alias, outputs, and approval fields.
- Records first-seen task IDs in a local SQLite receipt database.
- Prints a concise validation summary.

## What it deliberately does not do

- It does not launch OpenCode.
- It does not execute shell commands or task instructions.
- It does not read workspace files.
- It does not change issue labels or post comments.
- It does not install a Windows service, scheduled task, or startup entry.
- It does not access DarERP or any user project.

## Requirements

- Windows 10/11 or another Python 3.11+ environment.
- Standard library only; no third-party dependencies.
- A fine-grained GitHub token limited to this repository, with read-only Issues metadata/content permission.

Store the token outside files and source control, in Windows Credential Manager or another protected secret store. For a first local smoke test, set the environment variable `ASHRAF_BRIDGE_GITHUB_TOKEN` only in the current process environment. Never paste the token into ChatGPT, a task issue, config file, or logs.

## Setup

1. Copy `config.example.json` to `config.json`.
2. Keep the pinned owner and repository unchanged.
3. Set a polling interval from 30 to 900 seconds.
4. Keep `workspace_aliases` limited to aliases for a future disposable sandbox. No arbitrary filesystem paths are accepted.
5. Run once:

```powershell
py -3 worker\\bridge_worker.py --config worker\\config.json --state-db worker\\bridge_state.sqlite3 --once
```

For continuous manual monitoring, omit `--once`. Automatic Windows startup is a separate step and is not configured by this bootstrap.

## Task envelope

The observer currently accepts only `inspect_workspace` with empty inputs, an allowlisted workspace alias, and `approval.required=true`. This is validation-only; it does not imply approval or execution.

## Safety and next gate

This bootstrap is not yet an OpenCode executor. Before enabling execution, separately review the exact OpenCode CLI invocation, sandbox directory, task handler, result publishing permissions, approval binding, and recovery behavior. The initial executor must remain read-only and confined to a disposable sample workspace.

Stop the worker immediately if repository identity, task state, or local receipt state is unexpected.

## Guarded OpenCode sandbox runner (prepared, not executed)

`opencode_runner.py` is a separate smoke-test adapter. It is not connected to the GitHub queue and never accepts a prompt from an issue. It uses one fixed inspection prompt and the dedicated `sandbox/` directory only.

Execution is disabled by default and requires both:
- the explicit `--execute` command-line switch; and
- `ASHRAF_BRIDGE_OPENCODE_ENABLED=1` in the current process environment.

The sandbox contains a project-level OpenCode policy and a custom `bridge-reviewer` agent. The policy hard-denies shell, edit, external-directory access, web access, subagents, and skills. The agent allows only read/glob/grep discovery and denies all other actions. The runner also removes the bridge GitHub token from the child process environment, uses `shell=False`, disables stdin, and enforces a 120-second timeout.

**Important:** this is prepared code only. It has not been run against an installed OpenCode version, and the exact local OpenCode version must be checked before an owner-approved smoke test. No Windows startup task or background service is installed.

