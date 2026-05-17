# Agent Audit Schema

Every action the agent takes is logged as one row to a single audit store
(suggested: an indexed table or a Splunk index). This is non-negotiable for a
regulated telecom domain — every agent-generated change must be traceable from
the JIRA ticket back to the prompt, model, and tool calls that produced it.

The audit log is also the raw material for the eval harness and several
production metrics (B1, B4, B5).

## Row schema

| Field | Type | Required | Notes |
|---|---|---|---|
| `event_id` | UUID | yes | Globally unique. |
| `event_ts_utc` | ISO-8601 | yes | When the event happened. |
| `jira_id` | string | yes | e.g. `COMM-101`. Indexed. |
| `agent_role` | enum | yes | `planner` \| `implementor` \| `verifier` |
| `agent_version` | string | yes | Hash or semver of the prompt + scaffold pack. |
| `model` | string | yes | e.g. `claude-opus-4-7`, `gpt-5.3-codex`. |
| `event_type` | enum | yes | See list below. |
| `tool_name` | string | when applicable | e.g. `read_file`, `mvn_verify`, `git_commit`, `open_pr`. |
| `tool_input_hash` | string | when applicable | SHA-256 of the input payload (full payload elsewhere; hash kept inline for fast queries). |
| `tool_output_hash` | string | when applicable | SHA-256 of the output. |
| `files_touched` | array<string> | when applicable | Repo-relative paths. |
| `branch` | string | when applicable | e.g. `agent/COMM-101-reject-non-5g`. |
| `pr_url` | string | when applicable | Set on `pr_opened`. |
| `correlation_id` | UUID | yes | Joins all events for one JIRA story. |
| `parent_event_id` | UUID | optional | For event causality (e.g. `mvn_verify` was triggered by `commit`). |
| `outcome` | enum | yes | `ok` \| `failed` \| `escalated_to_human` |
| `notes` | string | optional | Free-text, ≤ 500 chars. **Must NOT contain CPNI/PCI fields** (CPNI-01, PCI-01). |

## Event types

| `event_type` | When it fires |
|---|---|
| `story_received` | Planner pulls a JIRA story. |
| `spec_drafted` | Planner posts a spec to JIRA. |
| `spec_approved` | Human approves the spec. |
| `branch_created` | Implementor creates a branch. |
| `tool_call` | Any tool the agent invokes (read_file, write_file, mvn_verify, etc.). |
| `commit` | Implementor pushes a commit. |
| `pr_opened` | Implementor opens a PR. |
| `verifier_review_posted` | Verifier posts its review comment on the PR. |
| `human_approved` | Human reviewer approves the PR. |
| `merged` | PR is merged. |
| `rolled_back` | The merge is reverted (incident link should populate `notes`). |
| `escalated` | Agent stopped and asked for human help. |

## CPNI / PCI safety rules for the audit log

- **`tool_input_hash` and `tool_output_hash` are stored, not the raw payloads in the indexed columns.** Raw payloads go to a separate object store with stricter access controls and a 90-day retention.
- The `notes` field is scanned by a CI lint job (regex from `agent/context/compliance-rules.md`); any match blocks the row from being written.
- Customer identifiers in the audit log: **`customerId` only.** Never `name`, `email`, or `phoneNumber`.

## Sample row (JSON)

```json
{
  "event_id": "5b4e2c1a-...-...",
  "event_ts_utc": "2026-05-15T14:23:11.412Z",
  "jira_id": "COMM-101",
  "agent_role": "implementor",
  "agent_version": "scaffolding/v0.4.0+ctx.v0.2.1",
  "model": "claude-opus-4-7",
  "event_type": "tool_call",
  "tool_name": "mvn_verify",
  "tool_input_hash": "sha256:8c1e...",
  "tool_output_hash": "sha256:f9a2...",
  "files_touched": [
    "app/src/main/java/com/example/commerce/service/OrderService.java",
    "app/src/test/java/com/example/commerce/service/OrderServiceTest.java"
  ],
  "branch": "agent/COMM-101-reject-non-5g",
  "correlation_id": "a8c0d712-...-...",
  "parent_event_id": "1f2b9e44-...-...",
  "outcome": "ok"
}
```

## Queries this enables

- **Per-ticket trace:** `WHERE correlation_id = '...'` returns the full agent action history for a JIRA story (compliance-required).
- **Per-PR rework hours (B4):** time between first `commit` from agent and first `human_approved` event.
- **Incident attribution (B5):** join `rolled_back` events to incident records on `pr_url`.
- **Model drift detection:** group eval scores by `agent_version` over time.
