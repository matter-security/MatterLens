# Tuya notes

Observed in the Tuya Smart app 7.13.3.

## Participants

Tuya needs no hub for Matter devices.

## Home sharing

Tuya shares through its cloud in two ways: a whole **home**, whose other
accounts join as members with a role, or a **single device** (below). Each
home has one **Home Owner**.

### Where to find it

1. On the home screen, tap the home name drop-down in the top-left corner,
   then **Home Management**, then the home.
2. **Home Settings** lists the **Home Member**s, **Add Member**, **Manage
   Permissions** (the roles) and **Delete Home**.
3. **Add Member** asks for a role (default Common Member) and a way to send the
   invitation: **App account**, **Messages**, or **Copy** (an invitation).
4. The invitee joins in their app: home name drop-down → **Home Management** →
   **Join a home**, or by accepting the invitation.
5. Tapping a member in Home Settings shows their account and **Family Role**.

### Roles

**Manage Permissions** shows the roles and what each may do:

| Role | Devices | Tap-to-Run, automations | Manage members | Manage homes |
| --- | --- | --- | --- | --- |
| Home Owner | Everything | Everything | Allowed | Allowed |
| Administrator | Manage and use | Manage and use | Allowed | Allowed |
| Common Member | Use all | Use all | Not allowed | Not allowed |
| Custom role (**Add Role**) | The selected devices | The selected ones | Not allowed | Not allowed |

MatterLens does not study custom roles.

### Sharing a single device

A device's **Share Device** page offers **Tuya Account**, **Messages**,
**Email**, **Copy Sharing Link** (the last three send the same link) and
**Share Over Matter**.

- **Tuya Account** (and the link) share the device through the Tuya cloud,
  without sharing the home: delegation like home sharing, for one device.
  - The recipient's device page shows only Device Information, Device From
    and **Remove Sharing**. The recipient controls the device but cannot share
    it on.
  - The owner sees the recipient under the device's Sharing Management →
    Members, with no permission setting.
- **Share Over Matter** opens a commissioning window and shows a pairing code
  for another ecosystem (Matter multi-admin).
