# MatterLens

MatterLens is an agent-assisted framework for analyzing security flaws in
vendor Matter ecosystems. The workflow has three stages:

1. `matterlens profile` profiles ecosystem behavior with a sequence of agent
   sessions driven by [`skills/`](skills/README.md).
2. `matterlens model` constructs a TLA+ model from a behavior profile, with
   agent sessions on the library in [`formal_model/`](formal_model/README.md);
   `matterlens check` checks it with TLC, with an agent repairing one root
   cause per round, and lists one counterexample per root cause.
3. `matterlens validation` tests each counterexample on the testbed and
   writes a procedure a person can follow to reproduce it.

## How to run

```console
python -m pip install -e .   # in a virtual environment
matterlens setup            # install the pinned harnesses and tools into .tools/
matterlens doctor           # check them
```

To look at a finished analysis first, `matterlens ui` opens the bundled Tuya
example ([`examples/`](examples/README.md)).

Prerequisites (Java, uv, Node, adb, ...), local tool settings and phone setup
(root, Frida, interception) are in [`toolbox/README.md`](toolbox/README.md);
the vendor folders in [`vendors/README.md`](vendors/README.md).

Before profiling a vendor, a person prepares the testbed (phones and accounts
are set in `testbed.local.toml`, see `testbed.example.toml`; a vendor may use
one phone for both roles):

1. The vendor app is installed and signed in on both phones (owner and guest
   accounts).
2. The owner has created a home, paired the vendor hub if there is one, and
   shared the home (or, if the app cannot, a device) with the guest, who has
   accepted.
3. Each phone has been connected in HTTP Toolkit once; afterwards
   `preflight --fix` opens HTTP Toolkit and reconnects the phones.
4. Leftovers from earlier tests are cleared (devices, `vdev list` /
   `vdev remove`, the guest's role).
5. `workspace/<vendor>/testbed-state.md` describes this state (from
   [`vendors/testbed-state.example.md`](vendors/testbed-state.example.md)).

From there the agent changes the sharing itself and asks a person for steps
it cannot do. Then:

```console
matterlens preflight xiaomi --fix
matterlens profile xiaomi --runtime opencode --model <provider/model> [--runtime-config providers.local.json]
matterlens profile xiaomi --runtime claude --model claude-opus-5-5    # after `matterlens login claude`
matterlens ui                                                          # watch runs, answer the agent
matterlens model xiaomi --runtime claude --model claude-opus-5-5      # from the latest profile
matterlens check xiaomi --runtime claude --model claude-opus-5-5      # one root cause per round
matterlens validation xiaomi --runtime claude --model claude-opus-5-5  # test the findings on the testbed
```

More in [`docs/`](docs/):

- [profiling.md](docs/profiling.md): a profile run, its directory, resuming;
- [modeling.md](docs/modeling.md): a model run, checking and its findings;
- [validation.md](docs/validation.md): testing the findings on the testbed;
- [human-help.md](docs/human-help.md): answering an agent that asks for help;
- [agent-runtimes.md](docs/agent-runtimes.md): harnesses and models, the run
  record, trying a single prompt.

## License

MIT, see [`LICENSE`](LICENSE). `toolbox/matter-chip-exp/source/chip-exp/`
is derived from the Matter SDK's chip-tool and stays under Apache 2.0.
