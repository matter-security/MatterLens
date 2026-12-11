---
name: matter-tool-guides
description: How to use the MatterLens testbed tools (decompiled app code, HTTP Toolkit, mobile-mcp, Frida, virtual Matter devices, chip-tool, chip-exp, matter-cred, app storage) . Shared by the stage skills (matter-profiling, ...).
---

# Matter tool guides

How to use each tool of the MatterLens testbed. They are shared by every stage; what a stage
is for, what it writes and which tools it allows are in that stage's skill.

| Need | Tool | Guide |
| --- | --- | --- |
| App code | decompiled files on disk (`rg`), smali, jadx CLI, jadx MCP server | `app-code.md` |
| Cloud traffic of both phones | http-toolkit MCP server; `intercept` switches a phone's interception | `traffic.md` |
| Drive the apps | mobile-mcp MCP server | `ui.md` |
| Hook app code at run time | `frida` | `frida.md` |
| Make the app send a request (UI-less or changed parameters) | `frida` | `frida-invoke.md` |
| Matter devices to add, inspect, reset | `vdev` | `virtual-device.md` |
| Decode certificates, keys, IPKs | `matter-cred` | `credentials.md` |
| App storage and native libraries | adb shell as root, `unzip`, `strings` | `app-storage.md` |
| A standard Matter controller (discover, join with a shared code) | `chip-tool` | `chip-tool.md` |
| A Matter controller from credentials you obtained (validation stage only) | `chip-exp` | `chip-exp.md` |
| Matter specification text | matter-spec MCP server | none needed |

Read a tool's guide before you first use the tool. Each tool's README in the
MatterLens repository (`toolbox/<tool>/README.md`) covers installation and
internals; you rarely need it.

## Rules for every tool

- **Only the tools your stage allows are there.** MatterLens leaves the
  others out of `PATH` and the MCP servers; do not install or fetch
  substitutes.
- **Name the phone in every call.** There are two phones and no default:
  `adb -s <serial>`, `frida -D <serial>`, the mobile-mcp `device` argument.
  The serials and device names are in your stage's testbed section.
- **Files**: `evidence/` holds what a document cites, `work/` is scratch,
  both in your working directory as your stage's skill defines them. When a
  claim rests on a command, save the command and its output in `evidence/`.
