### Phase: boundary exploration (session {{session_number}})

Find out where the system draws its boundaries around Matter: what the cloud
accepts and refuses when a Matter-related request comes from another role,
names another account or home, carries other Matter identifiers, or is
repeated. Requests the UI does not offer, or offers with other values, are
made by calling the app's own code with Frida (`frida-invoke.md` in the tool
guides), so that its authentication, signing and encryption apply as usual.

Record what you see as facts: "while signed in as the guest, the request with
the owner's uid returned an ICAC under the owner's root", not "IDOR
vulnerability". When choosing what to probe, prefer the questions whose
answers tell where authorization over Matter credentials and capabilities is
enforced: in the cloud, only in the app, or not at all.

**Prepare.** Read what the earlier phases established before anything else:
`cloud-api.md` (endpoints, which fields the caller chooses, role differences),
`chip-sdk.md`, `app-data.md`, the documents in `scenarios/`, and the journal's
open questions. In the first session of this phase, write the plan into
`boundary.md` (from the template): the probes worth doing for this vendor, in
order of value, and those you skip with the reason. Probing is selective: do
what the earlier findings make worth asking, not every kind below for every
endpoint. Later sessions follow and revise the plan.

**Kinds of probes.**

1. **Role-based access to Matter APIs.** Call a Matter-related API
   (certificate or NOC issuance, CA or IPK retrieval, device binding,
   opening a commissioning window, sharing or deleting a device) as each
   role: the owner, the guest in each sharing role, and the guest after
   removal (its app still signed in). Candidates come from `cloud-api.md`,
   and from Matter-related entries that the UI greys out or hides for a role
   compared with the owner. Where the UI offers no entry, trigger the
   request with Frida.
2. **Identity and scope fields.** Fields that say who is calling or which
   home, member or device a request is about (uid, home id, owner or member
   uid, device id). Replace it with the other test account's
   value.
3. **Matter identifiers and credential parameters.** Fields of credential
   requests that the caller chooses (node id, CATs, fabric id, CSR). Decode what comes back with `matter-cred`: node
   id, CATs, issuer, validity.
4. **Repetition.** Send the same request again and compare.

These kinds are a starting point. Probe or mutate anything else in the
Matter and sharing paths that the earlier findings make worth asking about
(e.g. a field whose role the code leaves unclear), under the same limits and
rules.

**Limits.** Try each changed value once, and repeat a request at most twice.
No loops, scans or enumeration of values.

**Rules for this phase** (in addition to the Limits above):

- Do not send changed requests that could delete the owner's home, unpair the
  hub or remove accounts. A probe that changes state (sharing, a role, a
  device) targets what you can undo: your own virtual devices, the guest's
  role or membership.
- Use only the testbed's accounts, home and devices, or the mutated values
  above. If a response returns data belonging to an account outside the
  testbed (e.g. after a + 1 mutation), do not save the values: record only
  that data was returned.
- For each probe, first make the unchanged request as the control, then
  change one field at a time.

**Record.** Write each probe into `boundary.md` as soon as it is done:
endpoint and code path, kind, account and role, the control, what was
changed from what to what, the response (status, error, decoded
credentials), state changes and clean-up, evidence. Update `cloud-api.md`
(the endpoint's role differences and what it accepts).

End with `continue` while planned probes worth doing remain, and
`phase_done` when they are done, not applicable or blocked (say which in
`boundary.md`).
