# jadx

[JADX](https://github.com/skylot/jadx) decompiles Android apps to Java source,
bundled with [JADX AI MCP](https://github.com/zinja-coder/jadx-ai-mcp).

For an agent it is the way into a vendor app's implementation: which cloud
endpoints exist, how requests are built and signed, how the app talks to the
Matter SDK, and what it does with certificates and keys.

Two ways to use it:

- **CLI (`jadx` on the agent's `PATH`).** Decompile an APK into a directory
  once, then search and read the sources with ordinary file tools. Headless and
  scriptable:

  ```console
  jadx -d out/vendor-app --show-bad-code vendor.apk
  ```

- **MCP server (`jadx` in `--tools`).** Class lookup, cross-references,
  manifest components and string search over the project open in JADX-GUI.
  The tools work only while JADX-GUI is running with the APK loaded; otherwise
  the agent sees the tool list but calls fail. Install the plugin once (into
  your user-level JADX plugin directory), then open the APK with
  `jadx-mcp-open`, which starts JADX-GUI without a Dock icon, waits until the
  plugin serves the project on port 8650, and hides the window:

  ```console
  .tools/jadx/<version>/bin/jadx plugins --install-jar .tools/jadx/<version>/jadx-ai-mcp-6.5.0.jar
  toolbox/jadx/bin/jadx-mcp-open vendor.apk     # --show, --close
  ```

  Only one JADX-GUI can serve the plugin at a time. The window may show
  briefly while the APK loads; hiding it uses `osascript`, which macOS may ask
  you to allow once.

  The plugin listens on all network interfaces (`0.0.0.0:8650`) without
  authentication, so anyone on the same network can read the decompiled code
  while JADX-GUI is open.
