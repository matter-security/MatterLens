### Phase: fact mapping (session {{session_number}})

Decide what the model contains before writing TLA+. Do not write the module
yet.

1. Read `{{skill_dir}}/reference/library.md`, the example (`Acme.tla`, `Acme.cfg`), the
   vendor notes (if present) and the profile: `summary.md` first, then the documents it links to, as far as
   they bear on Matter credentials, commissioning, control and delegation.
2. Write `model-notes.md` from its template:
   - **Entities**: each with its kind (Cloud, MobileApp, HubDevice,
     PhysicalDevice) and what it holds at the start (CA keys, NOCs, ACL),
     from `testbed-initial.md` and the profile.
   - **Threat model instance**: the sharing kinds (the vendor's cloud
     sharing of the home, of one device) and roles that exist, the
     roles to share in the cfg, which are admin roles (`AdminRoles`) and
     which normal roles may put a device into an ecosystem of the guest's
     own (`WindowRoles`; `reference/library.md`), each with its source,
     and whether the guest brings a device.
   - **Facts to model**: one row per fact that affects credentials, ACLs,
     sessions or delegation: the fact, its label and source, and the model
     element it becomes (an action, a guard, an initial value).
   - **Assumptions**: each behavior of the vendor's system the model needs
     that the profile did not establish, the behavior you will model, and
     why (what the profile or the vendor notes lean to).
   - **Left out**: what you abstract away and why.
3. Note in the journal what the model-construction phase should do first.

End with `phase_done` when every fact in `summary.md` that bears on the
model is placed (as an element, an assumption or a stated omission).
