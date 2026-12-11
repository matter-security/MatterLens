# matter-chip-tool

`chip-tool`, the Matter SDK's reference controller, as built together with
chip-exp. It has its own fabric (a test CA kept in its
storage directory) and joins a device only through a pairing code, the way
any other ecosystem would.

For an agent it is a standard Matter controller on the LAN: it lists the
devices that are open for commissioning (`discover commissionables`), and
once a device has been shared with it through the vendor app's Matter
sharing, reads that device's fabrics, NOCs and ACL. It never uses credentials
taken from a vendor app; that is chip-exp, which stays limited to PoC
synthesis. The wrapper in `bin/` puts only `chip-tool` on the agent's `PATH`.

Build it with chip-exp (see [`../matter-chip-exp`](../matter-chip-exp/)).
If that build is not in `../matter-chip-exp/source/build`, set it in
`toolbox.local.toml`:

```toml
[matter-chip-tool.paths]
build = "/path/to/build"   # the same build as matter-chip-exp
```
