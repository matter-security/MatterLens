"""Tests for running TLC and formatting its traces."""

import shutil
import tempfile
import unittest
from pathlib import Path

from matterlens.formal_analysis.tlc import (format_trace, parse_output, parse_value, rewrite_config,
                                             run_tlc, tla_tools_jar)
from matterlens.tooling import ToolError

CFG = """SPECIFICATION Spec
CONSTANTS
    Limit = 3     \\* the bound
    Flag = FALSE
INVARIANTS
    Small
    Typed
CHECK_DEADLOCK FALSE
"""

LOG = """TLC2 Version 2.19
Error: Invariant Small is violated.
Error: The behavior up to this point is:
State 1: <Initial predicate>
/\\ x = 0
/\\ r = (a :> [s |-> {}, n |-> 1] @@ b :> [s |-> {}, n |-> 2])

State 2: <Step line 9, col 5 to line 10, col 20 of module Counter>
/\\ x = 1
/\\ r = ( a :> [s |-> {k1}, n |-> 1] @@
  b :> [s |-> {}, n |-> 2] )

5 states generated, 3 distinct states found, 0 states left on queue.
"""

SPEC = """---- MODULE Counter ----
EXTENDS Naturals
CONSTANTS Limit
VARIABLES x
Init == x = 0
Step == x < Limit /\\ x' = x + 1
Spec == Init /\\ [][Step]_x
Small == x < 2
====
"""


class ConfigTests(unittest.TestCase):
    def test_invariants_and_overrides(self) -> None:
        text = rewrite_config(CFG, ["Other"], {"Flag": "TRUE", "New": "{}"})
        self.assertIn("    Flag = TRUE", text)
        self.assertIn("    New = {}", text)
        self.assertIn("INVARIANTS\n    Other\n", text)
        self.assertNotIn("Small", text)
        self.assertIn("CHECK_DEADLOCK FALSE", text)
        self.assertIn("Limit = 3", text)

    def test_definition_substitution(self) -> None:
        text = rewrite_config(CFG, None, {"Hook": "<- Strict", "Limit": "<- Other"})
        self.assertIn("    Hook <- Strict", text)
        self.assertIn("    Limit <- Other", text)

    def test_no_invariants(self) -> None:
        self.assertNotIn("INVARIANT", rewrite_config(CFG, []))


class OutputTests(unittest.TestCase):
    def test_counterexample(self) -> None:
        result = parse_output(LOG)
        self.assertEqual((result.verdict, result.invariant, result.distinct_states),
                         ("violated", "Small", 3))
        self.assertEqual([(s.number, s.action, s.module) for s in result.trace],
                         [(1, "Initial predicate", None), (2, "Step", "Counter")])
        text = format_trace(result.trace)
        self.assertIn("State 2  Step (Counter)", text)
        self.assertIn("x: 0 -> 1", text)
        self.assertIn("r[a].s: + k1", text)
        self.assertNotIn("r[b]", text.split("State 2")[1])

    def test_values(self) -> None:
        self.assertEqual(parse_value('[a |-> {x, "y, z"}, b |-> <<1, 2>>]'),
                         {"a": frozenset({"x", '"y, z"'}), "b": "<<1, 2>>"})

    def test_errors(self) -> None:
        self.assertEqual(parse_output("No error has been found.\n1 distinct states found").verdict, "ok")
        self.assertEqual(parse_output("Progress: 5 states checked.\nFinished in 07s at (x)").verdict, "ok")
        error = parse_output("Semantic error:\nUnknown operator: `Foo'.")
        self.assertEqual(error.verdict, "error")
        self.assertIn("Unknown operator", error.message)


class RunTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            self.jar = tla_tools_jar()
        except ToolError as error:
            self.skipTest(str(error))
        if shutil.which("java") is None or not self.jar.is_file():
            self.skipTest("java or tla2tools.jar missing")
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        (self.dir / "Counter.tla").write_text(SPEC)
        (self.dir / "Counter.cfg").write_text("SPECIFICATION Spec\nCONSTANTS\n    Limit = 3\n"
                                              "INVARIANTS\n    Small\nCHECK_DEADLOCK FALSE\n")

    def test_violation_and_override(self) -> None:
        result = run_tlc(self.dir / "Counter.tla", timeout=120)
        self.assertEqual((result.verdict, result.invariant, len(result.trace)), ("violated", "Small", 3))
        self.assertTrue((self.dir / "tlc-out" / "Counter.trace").is_file())
        held = run_tlc(self.dir / "Counter.tla", overrides={"Limit": "1"}, label="small", timeout=120)
        self.assertEqual(held.verdict, "ok")
        broken = run_tlc(self.dir / "Counter.tla", invariants=["Missing"], label="bad", timeout=120)
        self.assertEqual(broken.verdict, "error")


if __name__ == "__main__":
    unittest.main()
