### Phase: scenario exploration (session {{session_number}})

Operate the ecosystem as its users would and record what happens in the cloud,
on the device and in the apps.

**Decide what to do.** Read the briefing below and the reference list in
`{{skill_dir}}/scenarios.md`. The list is a starting point, not a checklist:
choose the scenario (or a small group of closely related ones) that is
applicable to this vendor and most worth doing next, given what the documents
already establish. Check in the apps that the feature exists and where it is
before committing to it. You may run a scenario that is not on the list when
it would reveal Matter or delegation behavior. Record the choice, and anything
you decide to skip with the reason, under the journal's *Next steps*.

**Run it.**

1. Check the current testbed state against the journal: which account has
   which role, which virtual devices exist (`vdev list`), what the apps show.
2. Before acting: `vdev mark <device> <scenario>` on the devices involved,
   save `vdev state <device>`, take a storage snapshot of the phones involved
   (`app-storage.md` in the tool guides), and clear the captured traffic
   (`events_clear`) once everything worth keeping from before is saved.
3. Act on the right phone with mobile-mcp. To add a device, follow *Adding a
   device to an app* in `virtual-device.md` (tool guides).
4. Where static recon found the code that issues or handles credentials, hook it
   with Frida during the scenario to capture what traffic does not show (CSRs,
   keys, plaintext of encrypted requests, NOC chains handed to the SDK).
5. After acting: save the Matter-related requests and responses, the device
   log since the mark (`vdev log <device> --since-mark --interactions`), the
   device state, and a screenshot where the UI result matters. Take another
   storage snapshot, compare it with the one before, and look at what
   appeared or changed. Decode every certificate and key you capture with
   `matter-cred`.
6. Write `scenarios/<name>.md` from the template, and update `cloud-api.md`,
   `chip-sdk.md` and `app-data.md`: confirm or correct **code** facts with
   **observed** ones.

Apply the cross-cutting rules in `scenarios.md` (compare roles; snapshot
before and after; background requests). Behavior the UI does not offer to a
role is not part of this phase: note it under the journal's *Open questions*
as a boundary-exploration candidate.

**Last, review the storage.** When no other scenario is worth doing, spend
one session on both phones' app storage in full and complete `app-data.md`:
every piece of Matter material, which scenario put it there, and what a
removed guest's phone still holds.

End with `continue` while applicable scenarios worth doing remain, and
`phase_done` after the storage review; *Next steps* then says which reference
scenarios were not applicable and why.
