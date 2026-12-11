# Aqara notes

Observed in the Aqara Home app 6.4.6.

## Home sharing

Aqara shares a whole **home**. The creator owns it; members join as
**member** or **Admin**.

### Where to find it

1. **Profile** tab: under the account, the current home shows its rooms and
   members, with a **+** next to the member avatars.
2. **+** asks for the **Member role**, then the invitee's e-mail or phone
   number (the invitation step itself has not been checked).
3. Homes are listed under the home name drop-down on the Home tab →
   **Home Management**. A home shared with you carries a share icon.
4. A member leaves from that home's **Home Settings** → **Exit Family** (the
   only other item there is the name).

### Roles

| Role | What the member can do |
| --- | --- |
| Owner | Everything, including removing the home |
| Admin | View and control devices, automations and scenes, and manage members |
| member | View and control devices, automations and scenes |

## Matter

- Aqara hubs act as Matter bridges: the hub's settings give a Matter pairing
  code for other ecosystems.

### Adding a Matter device

1. On the Home tab tap **+** (top right) → **Add Accessory**.
2. Under *Shortcuts* tap **Matter Devices**.
