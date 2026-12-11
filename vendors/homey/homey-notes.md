# Homey notes

Observed in the Homey app 10.1.4, and earlier with a Homey Pro mini. The
current test account uses **Homey Cloud**, without such a hub.

## Participants

- Matter needs a **Homey Pro** or **Homey Pro mini** hub. A new hub is set up
  from Home → profile picture → **My Homeys** → **Add New Homey**.

## Home sharing

A Homey is shared with other Homey accounts as **users** with a role. There is
one **Owner**.

### Where to find it

1. **More** tab → **Family & Guests** lists the users and their roles.
2. **+** (top right) → **Add User**: choose **Manager**, **Resident** or
   **Guest**, then **Share Invitation**, which creates a link to send by any
   app ("You can remove their access at any time"). The invitee opens it and
   signs in with their own Homey account.
3. The Owner edits a user by tapping it in Family & Guests.

### Roles

| Role | The app's description |
| --- | --- |
| Owner | The Homey's owner |
| Manager | Not recorded |
| Resident | "can manage Devices, Zones, Flows, Insights, and Variables" |
| Guest | Not recorded |

## Matter

- Matter devices are added in a home that has a Homey Pro (Devices → **+**).
- A Matter device can be shared with another ecosystem from the app, which
  opens a commissioning window on the device (Matter multi-admin).
