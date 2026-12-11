# matter-chip-exp

`chip-exp` extends the Matter SDK's `chip-tool` so that a controller can be
assembled from existing credentials (an RCAC/ICAC/NOC chain, its operational
key and the fabric IPK) instead of always minting its own.

For an agent it is the way to act on a Matter fabric with a given identity:
open CASE sessions, read and write attributes, commission devices, as a
specific controller would. It is offered only to the PoC-synthesis stage
(`stages = ["validation"]`), not to ecosystem profiling.

Its source is in [`source/`](source/). Build it once against a Matter SDK
v1.6.0.0 checkout (see [`source/README.md`](source/README.md#build)); the
build also produces the `chip-tool` and `chip-cert` that `matter-chip-tool`
and `matter-credentials` use. To keep the build elsewhere, set its directory
in `toolbox.local.toml`:

```toml
[matter-chip-exp.paths]
build = "/path/to/build"
```

The agent finds `chip-exp`, `chip-tool` and `chip-cert` on its `PATH`.
Credential manifests stay outside the MatterLens repository.
