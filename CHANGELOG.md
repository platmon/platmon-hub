# Changelog

## Unreleased

- Add the `filesystem_percent` alert condition: the fullest of an Agent's filesystems other than its root
  (`/home`, `/data`, a second drive), which `disk_percent` never covered. Without `warning` and `critical` it
  uses the Agent's `filesystem` levels. Existing alert configurations are unchanged: add a rule to use it
  (`alerts.example.json` has one). Node summaries gain the additive nullable `filesystem_percent`.

## 1.3.0 — 2026-12-24

A security release: upgrade every Hub. One change can need action: a Hub started with a `--bind` other
than loopback and opened by a DNS name needs `--allowed-host NAME`. The default loopback start is not
affected. The Hub HTTP API stays schema 1 and SQLite stays schema 9, so upgrading needs no migration.
Agents from platmon 1.0.0 on remain supported.

- **Security**: one Agent's answer can no longer stop polling for the whole fleet. Numbers beyond
  what any Agent reports (integers over 64 digits, floats that overflow) make that Agent's response
  invalid, and an unexpected failure for one node no longer ends the scheduler.
- **Security**: with a `--bind` other than loopback, Hub now checks the `Host` header, so a web page
  elsewhere cannot read the fleet through a name pointed at Hub (DNS rebinding). IP addresses,
  `localhost` and this computer's name (also with `.local`) are accepted. **If you open Hub by another
  DNS name, add `--allowed-host NAME`**; requests for unlisted names get 403 `untrusted_host`.
- **Security**: an Agent's whole response must arrive within 10 s (30 s for a replay page), so an Agent
  that sends a byte at a time is reported as a transport failure instead of holding a poll worker.

## 1.2.0 — 2026-11-15

Reads what platmon 1.4.0–1.8.2 added: the Agent contract's baseline moves to platmon v1.8.2, the
node detail shows the Agent's whole snapshot and observations, alerts can use each Agent's own
levels and leave Hub through an opt-in webhook, and the page follows platmon's number formats and
level colors. The Hub HTTP API stays schema 1 with additive fields (`levels` in node summaries;
`warning`, `critical`, `thresholds_from` in alert rows; `webhook` in `/api/alerts`), and SQLite
stays schema 9, so upgrading needs no migration. Existing alert configurations keep working
unchanged. Agents from platmon 1.0.0 on remain supported.

- The page writes numbers as platmon 1.8's frontends do (`frontends/ui-spec.json` at v1.8.2): a
  space before `%` and `°C` (`12.5 %`, `51.2 °C`) and sizes as `45.1G`, `14M`, `512K` instead of
  `45.1 GiB`. Warning and critical colors (status pills, last-known notes, alerts, errors) use
  platmon's `warn` and `crit` colors in both themes. The layout is unchanged (#73).

- Alerts can be delivered outside Hub: an optional `webhook` object in the alert configuration
  (`{"url": "https://...", "timeout_seconds": 5}`, off by default) makes Hub POST a small JSON
  document when an alert fires, escalates to critical or resolves; Pending and Recovering stay in
  Hub. A separate thread delivers from a queue of 256 transitions with up to three attempts, so a
  slow or failing endpoint never delays polling or evaluation. `/api/alerts` and the page show
  delivered, failed, dropped and queued counts and the last error, with the URL's scheme and host
  only. No proxy, no redirects, no credentials in the URL's user-info part (#72).

- The node detail has a Processes section for platmon 1.8.0's optional `processes` observation
  (`[processes] enabled = yes` on a Linux Agent): process counts and the busiest and largest
  processes with CPU (% of one core), resident memory, threads, state and cgroup unit. It is live
  only; History and raw capture still do not keep it (#71).

- A numeric alert rule for `cpu_percent`, `gpu_percent`, `memory_percent`, `disk_percent`,
  `hottest_c`, `battery_percent` or `wifi_signal_dbm` may leave out `warning` and `critical`; each
  node then uses the levels its Agent reports in `/api/status` `levels` (for temperature the board
  default, such as Raspberry Pi 75/80 and Jetson Orin 85/95, unless `[thresholds]` changes it). A rule
  with both values keeps them for every node. A node without a usable level gives unknown evidence.
  `alerts.example.json` leaves temperature, battery and Wi-Fi to the Agent. Node summaries carry the
  Agent's `levels`; node cards and the detail color CPU, GPU, memory, disk and the hottest
  temperature, and name the level reached, by those levels, and alert rows say when they use them (#70).

- The node detail shows more of each Agent's snapshot: memory, swap and root filesystem as used /
  total, pressure (PSI `some`/`full` avg10), packets per second and error/drop counts per network
  interface, reads/writes per second and time with I/O in flight per disk, the reason a rate is
  missing, and a Collectors table with every collector's state, reason and issues (#69).

- The node detail shows the Agent's Storage (per filesystem), Wi-Fi (per interface) and TCP connect
  probe (per target) observations, each with its state, age and the same Current / Last-known label
  as the battery; before, they were one row each under Independent observations (#68).

- The node detail's Power & battery section shows each battery's temperature (platmon 1.8.0 and
  later report `temp_c`; `N/A` for older Agents and batteries without a sensor), and History keeps
  it with the other battery fields, below zero included (#67).

- Read platmon 1.4.0–1.8.2 as documented: the Agent contract's baseline moves from platmon v1.3.0 to
  v1.8.2 with a section on what those releases changed for Hub (none of its endpoint schemas), and a
  synthetic 1.8.2 test covers the battery's `temp_c` and the optional `processes` group, which Hub
  accepts and drops (#66).
- An Agent that refuses Hub's `Host` name (platmon 1.8.0 and later answer `421 Misdirected Request`
  to a name not in their `[http] hosts`) is reported as the node error `host_refused` instead of
  `error`, and the node detail says how to fix it. The headline stays `error`.

- The README links to platmon's compatibility table for the platmon releases Hub reads,
  instead of stating a range of its own.

- Add `scripts/find-agents.py`, an operator tool run from a checkout that finds platmon Agents
  on named networks (or this host's own), reports each one's hostname, device, OS, version and
  replay support, marks it against a registry as registered, new or not answering, and with
  `--add` registers new Agents after confirming a name for each. It refuses more than 1024
  addresses and non-private networks unless asked. Hub itself still never scans or discovers.

- Add `deploy/platmon-hub-user.service`, a systemd user unit for a personal Linux computer
  that runs Hub from `~/.local/share/platmon-hub/venv` with the registry, DB and log under your
  home directory. It is installed with the other deployment examples and checked like the system
  unit (docs/guides/operations.md#linux-user-service).

## 1.1.1 — 2026-10-18

Packaging and documentation only; the application, HTTP API, registry and SQLite schema 9
are unchanged from 1.1.0, so upgrading needs no migration.

- Publish releases on PyPI: `pipx install platmon-hub` for a personal install, or
  `pip install --no-deps platmon-hub==1.1.1` into a dedicated service venv. The tag workflow
  builds the wheel once, verifies it through TestPyPI, attaches the same file to a draft
  GitHub release and uploads it to PyPI after approval, using Trusted Publishing.
- Add project URLs and classifiers to the package metadata, and use absolute links in the
  README so the PyPI project page renders. `scripts/check-package.py` rejects
  repository-relative README links.
- Document the PyPI install paths in the README and the operations guide, and keep service
  upgrades on the backup, stop, install and verify procedure.

## 1.1.0 — 2026-10-18

Compressed raw storage, per-node capture levels and downstream handoff. All changes are
additive to the 1.0.0 contract. Upgrading migrates the history database from SQLite schema 7
to 9 after a verified backup; returning to 1.0.0 requires restoring that backup. Handoff and
sampled capture are opt-in; with neither configured, storage behaves as in 1.0.0 apart from
compression of new raw rows.

- Report downstream handoff at `GET /api/handoff/status` and on the Data tab: delivered and
  acknowledged positions, spool use, unacknowledged raw bytes and age, losses by table and
  reason, and warnings before quota or retention deletes unacknowledged data. Add the
  [handoff guide](docs/guides/handoff.md) with the consumer obligations, a reference consumer
  test, and `scripts/benchmark-replay.py --handoff`. This completes ADR-0004.

- Run downstream handoff inside the Hub (ADR-0004 stage 3): `--handoff-spool`,
  `--handoff-spool-quota-mib`, `--handoff-spool-retention-days` and `--handoff-start now|existing`.
  Segments are built every 15 minutes, back to back after a size-capped one and on clean
  shutdown; acknowledgement files advance the acknowledged sequence; acknowledged segments
  expire with the spool retention and unacknowledged ones with the data retention, as a recorded
  loss; production pauses at the spool quota; `existing` backfills earlier rows in batches. All
  state changes go through the history writer. Startup validates the spool and retention.

- Add the handoff segment builder (ADR-0004 stage 2) and an offline
  `platmon-hub handoff --db DB status|enable|disable|build` command. `build` publishes the
  next segment (decoded raw rows, referenced envelopes, replay losses, gaps, events, Hub
  sessions, handoff losses, optional registry snapshot and a hashed, chained manifest) into
  `<spool>/<store id>/` and records it as delivered. It requires that no Hub uses the
  database; building inside a running Hub comes with acknowledgements in a later change.

- Prepare downstream handoff (ADR-0004 stage 1, SQLite schema 9): a store identity, a
  commit sequence assigned by triggers only while handoff is enabled, `gaps.gap_uid`, and
  `handoff_losses` recording retention and quota deletions of unacknowledged rows. Quota
  eviction prefers acknowledged rows once handoff is enabled. Handoff cannot be enabled
  from the command line yet; with it disabled, storage behaves as before. Upgrading takes a
  verified schema-8 backup.

- Add a per-node raw capture level (ADR-0007): registry `capture` is `auto` (default),
  `replay`, `sampled` or `off`, set with `platmon-hub nodes set-capture`. Sampled capture
  stores the `/api/stats` and `/api/observations` documents Hub already polls under the
  replay identity, marked `source: live_poll`, so Agents without replay (platmon 1.2.x)
  contribute full measurements under `auto`. `/api/replay/status` reports each node's level
  and each stream's source. The default level is not written to registry files.
- Correct the Agent contract: with raw capture Hub may hold a replay request beside the live
  request sequence, two connections per node at most.

- Store new raw publications compressed (ADR-0006, SQLite schema 8): `zlib` with a
  shared, reference-counted dictionary per stream, verified to decode to the identical
  JSON before commit, with JSON as the fallback. The raw quota charges stored bytes; on
  one x86_64 host stored payload was 6.4 % of its JSON size, about 185 MiB per node-day
  instead of about 1.7 GiB. Existing rows stay JSON. `raw-export` output is unchanged.
  `history.raw` reports compression counters. Upgrading takes a verified schema-7 backup;
  a downgrade needs that backup.

## 1.0.0 — 2026-10-17

First release. From this version the Hub HTTP API (schema 1 routes and fields), the
`platmon-hub` command's options and subcommands, the registry and alert-rule JSON
formats and the export formats follow MAJOR.MINOR.PATCH: a breaking change needs a
new major version ([release policy](docs/development/release.md#versioning)).
Supports platmon Agents 1.0.0–1.3.0. The `0.2.0rc1` candidate below was never tagged
or published; 1.0.0 includes it and the changes listed here.

### platmon 1.3.0 compatibility

- Declare platmon 1.0.0–1.3.0 support. 1.3.0 is additive for Hub: live schemas are
  unchanged, the new `/api/status` battery and Wi-Fi `levels` are ignored, and the
  released replay endpoints keep the contract raw capture already uses. The Agent
  contract is pinned to tag v1.3.0, with a synthetic 1.3.0 compatibility test.
- Correct the export guide: schema 7 stores busiest-interface and disk I/O rates.

### no backups of a new database

- Creating a History database no longer leaves a verified backup of each empty
  intermediate schema (`history.db.v1-backup-*` to `v6-backup-*`). Upgrading an
  existing database still backs it up before every migration.

### NPU and probe alerts

- Add `npu_percent` and `probe_failure_percent` alert conditions. The probe condition
  is the worst target's failed share of its recent TCP connect attempts; it follows the
  probe group's own freshness and is unknown when the group is stale or has no target.
- Node summaries gain an additive nullable `probe_failure_percent` field.

### pressure alerts

- Add `psi_cpu_some_avg10`, `psi_memory_some_avg10` and `psi_io_some_avg10` alert
  conditions from the Agent's pressure stall information, following core freshness.
  Node summaries gain an additive `pressure` object with the same three values.

### battery and Wi-Fi alerts

- Add `battery_percent` and `wifi_signal_dbm` alert conditions, where the low reading is
  the bad one: `warning >= critical`, compared at or below, recovering above warning plus
  hysteresis. They use the lowest present battery charge and the weakest connected signal
  from current observations. Node summaries gain both as additive nullable fields.

### pressure and I/O rate history

- History schema 7 adds nullable CPU/memory/I/O pressure (`some avg10`), busiest-interface
  network receive/send rates and summed physical-disk read/write rates to `core_samples`,
  with a verified pre-upgrade backup. Existing rows keep NULL.
- The History API, dashboard History chart, CSV export and report summaries include them.
  Daily summaries move to `summary_format_version: 3`; formats 1 and 2 remain readable.

### Agent replay and raw persistence

- Add opt-in full core/slow publication replay with bounded fair catch-up, per-stream
  coverage diagnostics and isolation from Live monitoring and alerts.
- SQLite schema 6 atomically commits raw pages, unavailable ranges, restart evidence
  and durable cursors; acknowledge only committed pages and safely retry duplicates.
- Require explicit raw retention/quota; bound the encoded ingress queue separately,
  preserve cursor/loss metadata through raw pruning, evict the oldest raw rows under
  quota pressure, and pause on storage errors.
- Add `raw-export` for bounded consistent JSONL ZIP exports with original collection
  times, receipt times, schemas, units and loss evidence. Existing CSV archives and
  reports remain summary consumers.

### platmon 1.2.0 compatibility

- Consume the additive platmon v1.1.0/v1.2.0 fields while retaining v1.0.0
  compatibility: status/stats schema 1 and observations schema 2 are unchanged.
- Show GPU/NPU driver, provider, usage and clocks, including detected devices
  without readings. Add NPU usage to node summaries, History, CSV exports and
  daily/monthly reports; missing readings remain null and idle zero remains zero.
- Add Power & battery details: power rails, fans, battery presence/charge/status,
  charge or energy capacity, full/design ratio, voltage, signed current/power,
  cycle count and external power's true/false/unknown state. Battery freshness
  follows its own observation, independent of core samples.
- Persist bounded battery observations with deduplication, continuity and optional
  error/recovery events; include them in opt-in observation exports and archives.
- History schema 5 adds nullable `npu_percent`, with a verified pre-upgrade backup.
  Daily summary format 2 includes NPU statistics; monthly reporting still accepts
  format 1 summaries, treating their NPU readings as unknown. Existing benchmark
  evidence remains evidence of schema 4, not a new schema-5 capacity measurement.

## 0.2.0rc1 — candidate (2026-10-11)

This candidate is prepared in source and CI artifacts. It has not been tagged,
published as a release or deployed by this work. Operational acceptance gates are
listed in [release policy](docs/development/release.md).

- SQLite history with a bounded asynchronous writer, deduplication, retention,
  independent observations, restart/gap evidence and migrations through schema 4.
- Bounded read-only History and Event APIs; local Canvas time-series graphs with
  missing data, extrema, generation boundaries and light/dark/mobile support.
- Local atomic registry CLI and validated hot reload preserving node UUIDs.
- Wheel packaging, backup command, rotating logs and opt-in Windows Task Scheduler /
  Linux systemd examples with separated configuration and state directories.
- Persistent transition events and sustained internal alerts with hysteresis,
  recovery, cooldown and conservative restart behavior.
- Optional tested TLS/auth proxy, HTTP admission bounds, loopback Host protection
  and redacted access logs. No writable HTTP administration or Agent control.
- Fixes: an Agent without `/api/observations` (404) or with an unknown observations
  schema is reported as unsupported/incompatible and no longer raises
  `optional_error`; an unusable `--nodes` file exits with a short explanation
  instead of a traceback; a web rename keeps the stored endpoint spelling
  (host case, implicit `:80`) instead of recording an endpoint change.
- Fixes: `--bind ::1` and other IPv6 literals work; a foreign or unresolvable bind
  address is explained instead of a traceback; a rejected write whose body arrives
  late no longer loses its response to a TCP reset on Windows; registry saves
  retry briefly while another program holds the file open on Windows; `HEAD` is
  answered on read-only routes (not on downloads).
- Dashboard: device cards keep keyboard focus across refreshes; Enable/Disable
  applies directly; status times are shown in UTC like the rest of the page; the
  Data tab's default range stays "last 24 hours" until edited.
- Synthetic 10/50/100-node evidence, a bounded ten-minute soak and fault tests;
  real three-device read-only checks on Linux and native Windows.

Compatibility: Python 3.9+ standard-library runtime; fixed default loopback 9787;
Agent schemas unchanged (status/stats 1, observations 2). Hub HTTP schema remains
1 with additive endpoints/fields. History now uses schema 4; downgrading code
requires a compatible backup, never an in-place schema downgrade. Custom loopback
Host names need proxy rewrite. See the resource budget for unresolved longer-soak
latency/memory trends and the security guide for authentication/session limits.

## Original Fleet Dashboard baseline

Commit `bdb77b5398751ad34c91711bbbe02191a5839f87`: explicit registry, independent
bounded HTTP Pull, current/last-known state and branded read-only Dashboard.
Existing two-device Windows field evidence remains documented separately and was
not reclassified as validation of the new persistence features.
