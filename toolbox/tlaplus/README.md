# tlaplus

The [TLA+ tools](https://github.com/tlaplus/tlaplus) 1.7.4 (`tla2tools.jar`:
the TLC model checker and the SANY parser), used by Model Construction and
Verification. Needs Java 11 or newer. `matterlens setup tlaplus` downloads
the pinned jar into `.tools/`.

For an agent the entry point is `tlc-check`, on its `PATH` in the `model`
stage. It runs TLC on a module with its cfg and prints one line with the
verdict, then the counterexample as steps that show only what each action
changed (TLC's own trace repeats every variable in every state):

```console
tlc-check Vendor.tla                               # the cfg's invariants
tlc-check Vendor.tla --inv RevokedCannotOperate    # other invariants
tlc-check Vendor.tla --inv ''                      # none: parse and explore only
tlc-check Vendor.tla --set UidIDOR=TRUE            # override a constant
tlc-check Vendor.tla --simulate 500 --depth 40     # random behaviours instead
```

It uses one TLC worker by default, so a counterexample is a shortest one, and
stops after `--timeout` seconds (600). The full log, the cfg used and the
formatted trace are written to `tlc-out/` next to the module. Modules of the
library in [`formal_model/`](../../formal_model/README.md) are found when they
are not next to the module. Exit code: 0 no violation, 1 violated, 2 error or
timeout.
