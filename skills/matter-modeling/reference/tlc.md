# Checking with TLC (`tlc-check`)

`tlc-check` runs TLC on a module with its cfg and prints one line, then the
counterexample as steps that show only what each action changed:

```console
tlc-check Vendor.tla                          # the cfg's invariants
tlc-check Vendor.tla --inv NeverCommissioned  # these invariants instead (repeat --inv)
tlc-check Vendor.tla --inv ''                 # none: parse and explore only
tlc-check Vendor.tla --set UidIDOR=TRUE --set 'SharedRoles={"Member"}'
tlc-check Vendor.tla --simulate 300 --depth 40   # quick random runs
```

- One worker by default, so a counterexample is a shortest one.
- `--timeout` (seconds, default 600) stops TLC; a check that does not finish
  is a model to shrink, not a result.
- Outputs go to `tlc-out/` next to the module: `<label>.log` (TLC's full
  output), `<label>.cfg` (the cfg used), `<label>.trace`. Name runs with
  `--label`.
- Exit code 0: nothing violated; 1: an invariant violated; 2: an error or a
  timeout.

## Reading the result

- `OK` / `VIOLATED <Invariant>` / `ERROR` / `TIMEOUT`, then the number of
  distinct states and the time.
- In a trace, `State N  Action (Module)` names the action taken; the lines
  under it are what changed: `+`/`-` for set elements, `old -> new` for
  values. State 1 lists the initial state without empty fields.
- An `ERROR` quotes TLC's message: a parse or semantic error with its line,
  `Deadlock reached` (the cfg needs `CHECK_DEADLOCK FALSE`), or an evaluation
  error such as applying a function outside its domain.
