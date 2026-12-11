# Google Home notes

Observed in the Google Home app 4.38.26.0.

## Home sharing

A Google Home **home** is shared with other Google accounts as **Admin** or
**Member**. Admins are peers: there is no owner and no ownership transfer.

### Where to find it

1. Profile picture (top right) → **Home settings**. The page shows the home's
   people; **See household** (or the people avatars) opens **Household**.
2. **Household → Add** (Admins only; a Member gets "You don't have
   permission") → the invitee's name or e-mail → **Admin** or **Member**; for a
   Member also the **Activity** and **Settings** toggles → Invite.
3. The invitee gets an e-mail and accepts in the app: profile picture →
   **Inbox** → Agree & join. Google Workspace accounts cannot be invited.
4. An Admin removes a person from Household → person → Remove this person.
   Anyone leaves from their own entry: **Leave this home** (for the last Admin
   this becomes Delete this home). **Switch home** in the profile menu, or the
   home icon at the top left, changes between homes.

### Roles

| Role | What the person can do |
| --- | --- |
| Admin | Everything: people, devices (add, remove, share), linked services, settings, history, deleting the home |
| Member | Control devices. Cannot manage people, add, remove or **share** devices, or link services. Optional: **Activity** (device and home history, up to 60 days) and **Settings** (device and home settings, automations) |

A Member's own page shows the role (not editable by them), both toggles and
**Leave this home**; the home's settings show "You have limited access".

## Matter

- A device's settings → **Linked Matter apps & services** is Google Home's
  Matter multi-admin page: it lists the other ecosystems (fabrics) on the
  device and links a new one by opening a commissioning window (pairing code
  or QR code). For a Member this entry, and **Remove device**, are greyed out.
