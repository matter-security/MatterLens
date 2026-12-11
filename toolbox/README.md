# Toolbox

Tools that agents and analysts use to observe a vendor's Matter ecosystem:
decompiling apps, intercepting traffic, driving phones, hooking app code and
reading the Matter specification. Each tool has a folder with a `README.md`
(what it is for) and a `tool.toml` recipe (version, install, check, and how an
agent reaches it).

| Tool | Agent access | Purpose |
| --- | --- | --- |
| [`jadx`](jadx/) | `jadx` on `PATH`, MCP server | Decompile vendor APKs and navigate the code |
| [`hermes-dec`](hermes-dec/) | `hbc-decompiler` on `PATH` | Decompile React Native Hermes bytecode bundles |
| [`apkeditor`](apkeditor/) | `apkeditor` on `PATH` | Merge split APKs into one APK for analysis |
| [`http-toolkit`](http-toolkit/) | MCP server, CLI | Intercept and inspect app-to-cloud traffic; `intercept` switches a phone on or off |
| [`mobile-mcp`](mobile-mcp/) | MCP server | Operate the vendor apps on phones and emulators |
| [`frida`](frida/) | `frida*` on `PATH` | Hook app code at run time |
| [`matter-spec-mcp`](matter-spec-mcp/) | MCP server | Look up Matter specification text with citations |
| [`android-emulator`](android-emulator/) | (run by the analyst) | The owner and guest phones as Android Virtual Devices |
| [`matter-credentials`](matter-credentials/) | `matter-cred` on `PATH` | Decode and convert Matter certificates, keys and IPKs |
| [`matter-chip-tool`](matter-chip-tool/) | `chip-tool` on `PATH` | A standard Matter controller: discover commissionable devices, read devices shared with it |
| [`matter-chip-exp`](matter-chip-exp/) | `chip-exp` on `PATH` (PoC synthesis only) | Act as a Matter controller with given credentials |
| [`matter-virtual-device`](matter-virtual-device/) | `vdev` on `PATH` | Virtual Matter devices to commission, inspect and reset |
| [`tlaplus`](tlaplus/) | `tlc-check` on `PATH` (model stage) | Check TLA+ models with TLC; readable counterexamples |

Agent harnesses such as OpenCode are not tools for the agent; their recipes
are in `src/matterlens/agent_runtime/harnesses/`.

## Prerequisites

Install these yourself; `matterlens setup` uses them but does not install them.

| Prerequisite | Version | Used by |
| --- | --- | --- |
| Java | 11 or newer | JADX, TLA+ tools |
| [uv](https://docs.astral.sh/uv/) | any recent | Python-based tools, `matter-spec-mcp` |
| Node.js with npm | 20 or newer | npm-based tools, OpenCode, `matter-virtual-device` |
| Android platform tools (`adb`) | any recent | `mobile-mcp`, device setup |
| HTTP Toolkit desktop app | any recent | `http-toolkit` |
| [ripgrep](https://github.com/BurntSushi/ripgrep) (`rg`) | any recent | agents searching decompiled app sources |
| [Matter SDK](https://github.com/project-chip/connectedhomeip) checkout | v1.6.0.0 | building `matter-chip-exp` (also gives `chip-tool`, `chip-cert`) |
| Matter Core Specification PDFs ([CSA](https://csa-iot.org/developer-resource/specifications-download-request/)) | 1.4 to 1.6 | building the `matter-spec-mcp` corpus |

`matter-chip-exp` and `matter-spec-mcp` ship their source in `source/`; build
each once as its `source/README.md` describes.

Agents run `rg` from their own shell, so it must be a real program on
`PATH`: a shell function or alias of that name is not visible to them.

## Usage

```console
matterlens setup            # install every pinned tool into .tools/
matterlens setup jadx       # install one
matterlens doctor           # check that every tool works
```

Installed tools live in `.tools/<tool>/<version>/` (ignored by git; override
the location with `MATTERLENS_TOOLS_DIR`). Give tools to an agent with
`matterlens agent --tools jadx,mobile-mcp` or `--tools all`: tools with an
MCP server are attached to the agent, and tools with `agent_path` entries are
put first on its `PATH`. A recipe's `stages` limits which workflow stages may
use it; `--stage profile` enforces that.

## Machine-specific settings

`toolbox.local.toml` at the repository root (ignored by git) holds settings
that differ per machine. A `local` tool needs its location set there, and any
recipe field can be overridden:

```toml
[matter-chip-exp.paths]
build = "/path/to/chip-exp-build"     # default: matter-chip-exp/source/build

[matter-credentials.paths]
build = "/path/to/chip-exp-build"     # the same build

[matter-chip-tool.paths]
build = "/path/to/chip-exp-build"     # the same build

[http-toolkit.paths]
executable = "/somewhere/else/httptoolkit-server"
```

## Recipe format

```toml
description = "..."
kind = "download"        # download | npm | python: installed and pinned
                         # system: installed by other means, only checked
                         # local: a checkout whose path is set in toolbox.local.toml
version = "1.2.3"        # required for installed kinds
requires = ["other"]     # toolbox tools to install first
stages = ["validation"]  # stages whose agents may use it (default: all)
agent_path = ["{dir}/bin"]

[[install.artifacts]]    # download, then verify against sha256
url = "https://..."
sha256 = "..."
unpack = true            # unzip into the install directory ("xz": decompress one file)

[install]                # npm
package = "name"

[install.python]         # python: a venv in {dir}/venv
packages = ["pkg==1.0"]  # and/or requirements = "{dir}/requirements.txt"

[paths]                  # named paths, usable as placeholders
executable = "{dir}/bin/tool"

[[check]]                # one or more; all must pass
command = ["{executable}", "--version"]
expect = '^1\.2\.3$'     # regular expression searched in stdout + stderr
exit_code = 0            # expected exit status (default 0)

[mcp]                    # optional: how an agent starts the MCP server
command = ["{executable}", "mcp"]
```

Placeholders: `{dir}` (install directory), `{tool_dir}` (the recipe's folder),
`{home}`, `{version}`, `{python}`
(the tool's venv interpreter), `{uv}` and `{node}` (found on `PATH`), and any
key of `[paths]`.
