# Task and Result Protocol

This document defines the proposed asynchronous protocol. It is a specification, not an installed implementation.

## 1. Transport

Use GitHub Issues in this private repository as the task queue. A future worker may poll the GitHub Issues API at a conservative interval. Do not use webhooks or expose an inbound port on the Windows machine in the initial version.

Suggested labels:
- `bridge:queued`
- `bridge:running`
- `bridge:needs-approval`
- `bridge:completed`
- `bridge:rejected`
- `bridge:failed`

The worker must verify the repository identity and labels before processing. Labels are workflow state, not authorization.

## 2. Task body

Use a fenced JSON block with this schema:

```json
{
  "protocol_version": "1",
  "task_id": "UUID",
  "task_type": "inspect_workspace",
  "created_at": "ISO-8601 UTC timestamp",
  "expires_at": "ISO-8601 UTC timestamp",
  "workspace_id": "approved-workspace-alias",
  "inputs": {},
  "requested_outputs": ["summary", "evidence"],
  "approval": {
    "required": true,
    "approval_reference": null
  }
}
```

Rules:
- The task ID must be a UUID and must match the issue metadata recorded by the worker.
- Timestamps must be valid UTC ISO-8601 values.
- Reject expired tasks and unsupported protocol versions.
- `workspace_id` is an alias from a local allowlist, never an arbitrary path.
- `task_type` must be in the worker's compiled/configured allowlist.
- `inputs` must be validated against a task-type-specific schema.
- No free-form command, executable path, script body, or shell fragment is accepted.
- The initial implementation should support read-only inspection tasks only.

## 3. State transitions

`queued -> running -> completed | failed | rejected | needs-approval`

The worker must:
1. Claim one eligible task.
2. Persist a local execution receipt before doing work.
3. Validate schema, expiry, repository, workspace, and task allowlist.
4. Stop if approval is required but not independently verified.
5. Execute only the approved task handler.
6. Publish a sanitized result and artifact hashes.
7. Mark the task terminal and refuse replay.

A crash must not cause a task to execute twice. If state is ambiguous, move to manual review rather than retrying automatically.

## 4. Result format

Post a concise issue comment containing:

```json
{
  "protocol_version": "1",
  "task_id": "same UUID",
  "status": "completed",
  "started_at": "ISO-8601 UTC timestamp",
  "finished_at": "ISO-8601 UTC timestamp",
  "summary": "Short factual summary",
  "checks": [],
  "artifacts": [
    {
      "path": "results/<task-id>/report.md",
      "sha256": "hex digest"
    }
  ],
  "warnings": []
}
```

Only sanitized, task-scoped artifacts may be committed under `results/<task-id>/`. Never upload secrets, raw environment dumps, personal data, production database files, backups, or unrelated workspace files.

## 5. Initial supported task class

The first implementation should be limited to read-only inspection of a dedicated test workspace containing non-sensitive sample files. It must not inspect arbitrary user directories or DarERP.

## 6. Approval model

Approval must be a separate owner action bound to the exact task ID, task type, workspace, and requested scope. A comment or label alone is not a sufficient approval signal. The approval mechanism must be designed and reviewed before any task requiring approval is enabled.
