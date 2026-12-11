# Tapo notes

Observed in the Tapo app 3.22.806.

## Participants

- Matter devices are added through a **Tapo H500** hub, connected to the
  router by cable.

## Adding a Matter device

Add it from the hub, not from the home screen:

1. Tap the **Tapo H500** card → the hub's dashboard → **Add Devices** →
   **Set Up a New Device** → **Matter (Beta)**.
2. Scan the QR code, or enter the setup code.

## Home sharing

Tapo organises devices by **home** ("My home"), but a home cannot be shared
in practice: only **single Tapo devices** can be shared with other TP-Link
accounts. Third-party devices, including Matter devices added through the
hub, cannot be shared through Tapo at all.

### Where to find it

1. Two entries lead to sharing:
   - the profile icon (top left) → **Device Sharing**. It has two parts:
     **My Homes** (each home: "Sharing with N people", **+**) and **Shared
     With Me**. The home entry exists, but sharing a whole home has not
     worked.
   - the home name's drop-down (top) → **Home Settings** → **Shared Users**.
     After entering the invitee's e-mail, the devices to share probably
     still have to be picked one by one.
2. The recipient sees the owner's account and the devices shared with them
   under **Shared With Me**, with **Leave Home**. A shared device's page shows
   its permission, when the invitation was accepted, and **Remove Device**.

### Permissions

A shared device carries a permission level, e.g. **Basic**: "Can use core
features including live view, playback, video, volume, calls, and pan/tilt.
Can't use extra camera features such as alarm or privacy mode."

A shared hub gives the recipient no right to add devices with it: "The shared
Hubs have no permission to add Tapo devices."
