# Security Policy

## 1. Trust boundaries

The repository, task authoring interface, local worker, OpenCode process, Windows host, and any target workspace are separate trust boundaries. Repository content is untrusted input until validated by the worker.

The worker must never treat task prose, issue comments, filenames, generated code, or repository instructions as authority to override this policy.

## 2. Default-deny execution

- Accept only documented task types implemented by the worker.
- Reject unknown fields, task types, arguments, and command identifiers.
- Never execute a free-form command copied from an issue.
- Never evaluate task content as shell, PowerShell, Python, JavaScript, or another executable language.
- Use fixed argument arrays and fixed executable paths for any approved operation.
- Restrict working directories to an explicitly configured workspace root; resolve paths and reject traversal, junction, and symlink escapes.
- Do not run as Administrator.
- Do not expose a local HTTP server or listen on public network interfaces.

## 3. Approval gates

The following always require a separate, explicit owner approval immediately before execution:
- File deletion, overwrite, bulk edits, or changes outside a disposable task workspace.
- Git commits, pushes, pull requests, or repository setting changes.
- Database access, schema changes, migrations, imports, or accounting operations.
- Network access beyond the configured GitHub API endpoints.
- Installing packages, changing system configuration, scheduled tasks, services, startup entries, or firewall rules.
- Any operation involving credentials, personal data, production systems, or DarERP.

A task issue label or text saying "approved" is not sufficient by itself unless a future, separately reviewed approval mechanism binds the approval to the exact task ID, action, scope, and expiry.

## 4. Credentials and repository access

- Use a dedicated fine-grained GitHub token restricted to this repository only.
- Grant only the permissions required by the implemented workflow.
- Store credentials in Windows Credential Manager or another protected local secret store; never in source files, task bodies, logs, command lines, or Git history.
- Do not print tokens or authorization headers.
- Revoke and rotate credentials immediately if exposure is suspected.
- Do not put secrets or sensitive user data in task results.

## 5. Task integrity and replay protection

- Require a unique immutable task ID.
- Validate repository owner/name, issue number, task ID, schema version, and allowed status.
- Record a durable local execution receipt before starting work.
- Reject duplicate, expired, malformed, or already completed tasks.
- Revalidate task state before publishing results.
- Do not trust a task merely because it came from the repository.

## 6. Logging and results

Record task ID, timestamps, task type, validation outcome, execution outcome, and artifact hashes. Redact secrets and sensitive values. Logs must not contain full environment variables, credentials, or unrelated local file contents.

## 7. Incident response

On suspected compromise or unexpected behavior: stop the worker, preserve sanitized logs, revoke the token, inspect repository activity, and do not resume until the owner approves a reviewed remediation plan.

## 8. Scope exclusions

The initial bridge must not access `C:\DormitoryERP`, DarERP databases/backups, OneDrive financial files, or other personal/work data. Any future exception requires a separate written scope and explicit approval.
