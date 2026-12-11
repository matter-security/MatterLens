# Testbed state: <vendor>

<!-- Copy to workspace/<vendor>/testbed-state.md (local, not committed) and
keep it true before each new profile run. MatterLens copies it into the run
as testbed-initial.md, and the agent takes it as the state the run starts
from; the agent's journal records changes after that. -->

## Accounts and phones

| Role | Phone | Account id (as the app or its traffic shows it) | Region |
| --- | --- | --- | --- |
| owner | <emulator / phone, adb serial> | <id> | <region> |
| guest | <emulator / phone, adb serial> | <id> | <region> |

## Home and hub

- Home: <name>, owned by the owner account.
- Hub: <model>, paired to that home.

## Sharing

- The home is shared with the guest as **<role>**, accepted.

## Matter devices in the home

- None. <!-- or list each device that is there on purpose, and how it was added -->

## Leftovers and quirks

<!-- Anything the agent would otherwise have to discover: earlier test
devices, material earlier runs left in the apps, app problems. -->
- None.
