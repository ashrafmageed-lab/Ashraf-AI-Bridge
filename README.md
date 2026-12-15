# Ashraf AI Bridge

A private, asynchronous handoff channel between ChatGPT and a locally running OpenCode worker on Windows.

## Status

**Documentation only.** No worker, scheduler, GitHub token, local command execution, or DarERP integration has been installed or enabled.

## Intended workflow

1. ChatGPT creates a task record in this repository.
2. A locally controlled OpenCode worker checks for queued tasks.
3. The worker validates the task against the security policy and execution allowlist.
4. Tasks requiring approval remain paused until the owner explicitly approves them.
5. The worker posts a structured result and, when appropriate, commits output files under `results/<task-id>/`.
6. ChatGPT reads the result during a follow-up interaction.

This is asynchronous polling, not a guaranteed instant push notification into the ChatGPT conversation.

## Safety principles

- Default deny: unknown task types and commands are rejected.
- No arbitrary shell, PowerShell, Python, or script execution from task text.
- No secrets, tokens, credentials, personal records, or production databases in GitHub.
- No access to `C:\DormitoryERP` or any DarERP repository/database unless separately scoped and explicitly approved.
- Destructive, network-facing, privileged, financial, migration, and production actions require a separate explicit owner approval.
- Each task has a unique ID and may be executed at most once.
- The worker runs under a dedicated, least-privilege Windows account and a restricted workspace.

## Documents

- [Security policy](SECURITY.md)
- [Task and result protocol](PROTOCOL.md)
- [Worker setup boundary](worker/README.md)

## Current boundary

Creating these documents does not authorize installing software, creating credentials, starting a background process, accessing local files, or executing tasks. Those require separate review and explicit approval.
