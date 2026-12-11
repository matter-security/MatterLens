### Phase: model construction (session {{session_number}})

Write `{{module}}.tla` and `{{module}}.cfg` from `model-notes.md`, and make
the model check.

1. Start from the templates (first session) or the current files. Write the
   sections in order: entities, initial state, cloud APIs, Matter flows,
   delegation, `Next`. Cite the profile in a comment on each action.
2. Check as you go with `tlc-check {{module}}.tla` (see `{{skill_dir}}/reference/tlc.md`):
   - **parses and type-checks**: no errors, `CoreStructuralInvariant` and
     `HomeTypeOK` hold (the cfg's invariants);
   - **normal flows are reachable**: each witness is VIOLATED, e.g.
     `tlc-check {{module}}.tla --inv NeverCommissioned`, `NeverToggled`,
     `GuestNeverDelegated`, and any witness you add for a vendor flow the profile
     describes, stated as the flow's outcome (e.g. an Admin guest adds a
     device to the owner's home). A witness that holds means a flow cannot
     happen: fix the model, not the witness;
   - **it finishes**: with each shared role on its own (`--set
     'SharedRoles={"Member"}'`) a check finishes within a few minutes.
3. Do not tune the model to make security properties hold or fail. Checking
   them is the next stage's job; you may run them to see that they evaluate,
   but report nothing about them.
4. Keep `model-notes.md` true to the model: every action, assumption,
   abstraction and library change.

End with `phase_done` when the model parses, every witness is reachable,
every shared role finishes, and `model-notes.md` matches the model;
`continue` otherwise.
