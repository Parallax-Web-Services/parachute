# Parachute engineering baseline

Status: implementation specification, 2026-12-09. The current planner is not a transfer engine.

## Starting point

The audited baseline at f388f3c has a browser-only offline planner, WHM primary-domain capture via parachute-capture.py, Forge JSON import, private HTML and JSON manifests, a template embedding script and Python fixture tests. Preserve this workflow, including owner-only output permissions, no credential export, and no network or source mutations by the capture helper. Existing inputs are not complete hosting-account inventories.

## Objective

Reproduce a supported hosting workload on independently managed infrastructure without compromising or deleting its source. PCP is a destination adapter; maintain portable manifests and avoid hard-wiring Parachute to a single control panel. Existing provider-export-only use remains supported.

## Workflow

Discover -> Plan -> Capture -> Restore -> Verify -> Authorized cutover -> Recover.

Each stage produces a typed, versioned record with status, warnings, unknowns, inputs/outputs, source and destination identity, checksums where appropriate, and timestamps. Persist durable operation IDs; retries are idempotent, resumable and scoped. Distinguish operator observations from automated verification. Unknown resources and unsupported features are explicit blockers, never silently dropped.

| ID | Scope | Acceptance |
| --- | --- | --- |
| PAR-001 | Expand discovery/manifest: account ownership and primary/addon/alias domains, redirects, document roots, runtime versions, DB names/users, DNS records, certificates/expiry, scheduled tasks, mailbox/forwarding inventory and unknowns. Validate input and pagination. | Existing WHM/Forge fixtures still pass; schema version and migration documented; exports omit raw provider records, credentials, private keys and file contents. |
| PAR-002 | Read-only capture using authorized source access, application files and consistent DB export; protected archive/checksums, secure storage and bounded extraction. | Capture synthetic/authorized nonproduction site with DB; source unchanged; secret-bearing archive access restricted and encrypted; no unsafe symlinks, path traversal, or raw secrets in manifest/logs. |
| PAR-003 | Map to PCP destination resources, dry-run dependency/conflict checks, provision scoped site/DB/user/runtime, stage file and DB restore. | Repeat restore without duplication; correct file ownership and DB scope; unsupported runtime or existing foreign site stops execution. |
| PAR-004 | Compare content/files/checksums, database state, runtime, redirects, HTTP/HTTPS behavior and operation history; prepare cutover/rollback plan. | Validate via authorized staging name or local host override without production DNS edits; prove recovery to original test service, and document reconciliation of writes. |

## Cutover and rollback

Cutover is separate from capture and staging. Require explicit operator authorization, a backup and successful preflight, old/new routing records, certificate validation, a write-freeze or synchronization strategy, a rollback threshold and a reconciliation plan for writes made after cutover. Keep source and original routing intact until operator accepts the destination. Never terminate a source account or edit live DNS implicitly. A failed restore must not alter the source. Rollback returns traffic only with explicit authorization and accounts for data changes; a DNS reversal alone does not recover post-cutover data.

## Compatibility gates

P0: one nonproduction PHP site, primary domain, files and MySQL/MariaDB database; runtime matching; DNS export/preview; staged HTTP and HTTPS verification. Inventory addon domains, redirects, cron, mail and certificates even if unsupported. Public certificate issuance requires an authorized domain or supported challenge; local CA tests are labeled separately.

General hosting migration release requires verified transfers for addon/alias domains, redirects, cron, mailboxes/messages, forwarders, MX and DNS records, tenant/account ownership and permissions, quotas and reseller delegation, plus consistent DB/mail synchronization. Do not advertise full migration parity while any of these are unsupported.

## Validation and evidence

Run the existing Python unittest suite; rebuild embedded planner via scripts/embed_planner.py whenever hosting.html changes. Add manifest schema/fixture tests, hostile archive and secret-redaction cases, idempotent staging, failed restoration, and recovery tests. Use synthetic data or a specifically authorized nonproduction source. Record pinned source/destination revisions, redacted manifests, archive integrity receipt, application checks, database checks, staging/rollback evidence and known gaps. No real source mutation, production cutover or credential disclosure in the baseline sprint.

Definition of done: a real PHP test application and database are captured from a realistic source, restored via PCP, independently verified on the destination, and the recovery path demonstrated, while preserving the original.

Related: [PCP](https://github.com/Parallax-Web-Services/pcp), [Nebula](https://github.com/Parallax-Web-Services/nebula).
