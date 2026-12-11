# Example: Tuya

`workspace/tuya/` holds one end-to-end run on the Tuya Smart app: a profile
run, the model run built on it, and the validation run that tested its
finding on the testbed. `matterlens ui` shows it when the repository has no
`workspace/` of its own (or `matterlens ui --workspace examples/workspace`),
opening the model run's checking chain.

The example is trimmed:

- only the first checking round and its finding (`tuya-01`) are kept; the
  other violated cells of the check matrix are marked `withheld`;
- session prompts, screenshots, traffic captures, harness logs and scratch
  folders are left out;
- local paths, accounts, device identifiers, tokens and locations are
  replaced with placeholders.
