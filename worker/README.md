# Local Worker — Implementation Boundary

No worker code is installed or enabled yet.

## Intended host

- Windows desktop controlled by the owner.
- Dedicated, non-administrator Windows account.
- Dedicated, non-sensitive workspace directory.
- Outbound HTTPS access only to the required GitHub API endpoints.
- Conservative polling; no inbound listener, public endpoint, or webhook receiver.

## Before implementation

A separate owner-approved implementation plan must specify:
1. Exact OpenCode version and invocation method.
2. Exact Windows workspace path and allowed workspace aliases.
3. GitHub authentication method and minimum token permissions.
4. Polling interval, task claim strategy, and replay protection.
5. Exact read-only task handlers and argument schemas.
6. Sanitized logging, artifact retention, and SHA256 generation.
7. Stop conditions, recovery behavior, and uninstall procedure.

## Initial execution restriction

The first worker version must only inspect a dedicated sample workspace. It must not:
- Run arbitrary commands from GitHub issue text.
- Access `C:\DormitoryERP` or any DarERP database or backup.
- Modify source files, Git history, repository settings, or system settings.
- Install services, scheduled tasks, startup entries, or packages.
- Perform migrations, financial operations, or production actions.

A later capability requires a separate design review and explicit owner approval. Merely creating this document does not authorize installation or execution.
