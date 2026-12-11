# Running a profile

`matterlens profile` runs Ecosystem Behavior Profiling for one vendor: a
sequence of agent sessions driven by the
[`matter-profiling`](../skills/README.md) skill.

```console
matterlens preflight xiaomi --fix        # optional; profile runs it too
matterlens profile xiaomi --model <provider/model> [--runtime-config providers.local.json]
matterlens profile xiaomi --print-prompt # show the first session's prompt, run nothing
```

The command runs the preflight (with fixes), then sessions until every phase
is done: `static-recon`, `scenario-explore`, `boundary-explore`,
`consolidation` (`--phases` picks others for a new run). To run a run's
later phases afterwards, give `--run <run>` with the longer list, e.g.
`--phases static-recon,scenario-explore` after a static-recon-only run.

## Preflight

`matterlens preflight <vendor>` checks what can be checked automatically:
tools, the vendor's notes, the testbed state file, `app.toml` and the
checksums of every file it lists (installed APKs, the analysis APK, other
analysed files), both phones' connection, network, Wi-Fi name (when `app.toml` sets
`[requirements] wifi_name_matches_hub`) and app version, frida-server, HTTP
Toolkit interception and its CA as a system certificate (a phone's first
connection is made by a person, see
[`toolbox/http-toolkit`](../toolbox/http-toolkit/README.md)), that JADX-GUI
serves the vendor's APK at the version in `app.toml`, and that decompiled Java
and smali of it exist in `decompiled/` next to the APK. Together these tie the
code the agents read to the app on the phones.

Some checks warn and the run still starts:

- a file without a recorded checksum;
- a component (`app.toml` `[[components]]`, e.g. Google Play services for
  Google Home) at another version on a phone than the one analysed: such
  packages update on their own;
- no routable IPv6 address (ULA or global) on the host's LAN interface: some
  hubs (Xiaomi's) reach virtual devices only over one.

`--fix` repairs what it can: an emulator's
Wi-Fi, installing the app on an emulator, starting frida-server, opening
HTTP Toolkit and intercepting a phone again (`intercept on`), opening
JADX-GUI, decompiling (minutes for a large app). Sign-in and sharing are not
checked.

## The run directory

A run lives in `workspace/<vendor>/profiles/<run>/`:

- the agent's documents and `evidence/`;
- `journal.md`, the handover from one session to the next (only its testbed
  state, open questions, next steps and current-session notes go into the
  next prompt);
- `testbed-initial.md`, the testbed state the run started from;
- `profile.json`, the run's state;
- `access-audit.md`, written when the command exits: host paths in the
  agents' tool calls outside the folders the task allows (rule-based, so it
  is evidence rather than a guarantee);
- `devices/`, the run's virtual Matter devices (`vdev` works here during
  the run). They run detached, so MatterLens stops them when the command
  exits and starts the same ones again when the run is continued;
- `sessions/NN-<phase>/`, one per session: the run record, the agent's
  `end.json`, `traffic.har` (all HTTP traffic HTTP Toolkit captured during
  the session) and `human/` (the session's requests to a person and their
  answers, so they go wherever the session goes).

## Sessions

Each session ends with the agent choosing `continue`, `phase_done` or
`paused_for_human`. Once its request is answered ([human help](human-help.md)),
a paused session is followed by a fresh session that is told the question
and the answer (a fresh conversation also gets past content a safety
classifier stopped). A session that was cut off (Ctrl-C, a stopped run, a
timeout) is continued in its own conversation when the command is run again.

- Rerunning the command resumes the latest unfinished run; `--run <name>`
  picks one, `--new` starts another.
- `--note "..."` passes a message to the next session, e.g. what a person
  fixed on the testbed.
- Limits are generous on purpose: `--session-timeout` (default 4 h; time spent
  waiting for a person does not count) and `--max-sessions` (default 60).
