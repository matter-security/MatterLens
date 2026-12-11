"""The TLA+ library and its fictional example model check as documented."""

import shutil
import tempfile
import unittest
from pathlib import Path

from matterlens.formal_analysis.tlc import library_directory, run_tlc, tla_tools_jar
from matterlens.tooling import ToolError

EXAMPLE = library_directory() / "examples" / "Acme.tla"
WINDOWS = Path(__file__).parent / "fixtures" / "formal" / "WindowShare.tla"


class TlcTestCase(unittest.TestCase):
    def setUp(self) -> None:
        try:
            jar = tla_tools_jar()
        except ToolError as error:
            self.skipTest(str(error))
        if shutil.which("java") is None or not jar.is_file():
            self.skipTest("java or tla2tools.jar missing")
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.out = Path(self._tmp.name)

    def check(self, label, invariants=None, **overrides):
        return run_tlc(self.MODULE, invariants=invariants, overrides=overrides or None,
                       out_dir=self.out, label=label, timeout=300)


class AcmeExampleTests(TlcTestCase):
    MODULE = EXAMPLE

    def test_structure_and_properties_hold_for_a_member(self) -> None:
        result = self.check("all", ["CoreStructuralInvariant", "HomeTypeOK", "AcmeTypeOK",
                                    "NormalGuestCannotAdminister", "RevokedCannotOperate"],
                            SharedRoles='{"Member"}')
        self.assertEqual(result.verdict, "ok", result.summary())

    def test_normal_flows_are_reachable(self) -> None:
        for witness in ("NeverCommissioned", "NeverToggled", "GuestNeverDelegated"):
            with self.subTest(witness=witness):
                self.assertEqual(self.check(witness, [witness]).verdict, "violated")

    def test_roles_differ(self) -> None:
        member = self.check("member", ["RevokedCannotOperate"], SharedRoles='{"Member"}')
        self.assertEqual(member.verdict, "ok")
        admin = self.check("admin", ["RevokedCannotOperate"], SharedRoles='{"Admin"}')
        self.assertEqual(admin.verdict, "violated")
        self.assertIn("IssueLocalNOC", [state.action for state in admin.trace])


class CommissioningWindowTests(TlcTestCase):
    """A fabric of the guest's own counts only where its role may not add one;
    a window the removal leaves open with the guest's passcode always counts."""
    MODULE = WINDOWS
    PROPERTIES = ["CoreStructuralInvariant", "HomeTypeOK", "NormalGuestCannotAdminister",
                  "RevokedCannotOperate"]

    def test_the_guest_fabric_is_reached_while_shared_and_after_removal(self) -> None:
        for witness in ("NeverGuestFabricWhileShared", "NeverGuestFabricAfterRemoval"):
            with self.subTest(witness=witness):
                self.assertEqual(self.check(witness, [witness]).verdict, "violated")

    def test_a_fabric_of_its_own_is_by_design_for_a_window_role_and_after_removal(self) -> None:
        result = self.check("by-design", self.PROPERTIES)
        self.assertEqual(result.verdict, "ok", result.summary())

    def test_a_role_the_app_does_not_offer_it_to_escalates(self) -> None:
        result = self.check("no-window-role", ["NormalGuestCannotAdminister"], WindowRoles="{}")
        self.assertEqual(result.verdict, "violated")
        self.assertEqual(result.trace[-1].action, "GuestCompletes")

    def test_a_window_the_removal_leaves_open_persists(self) -> None:
        result = self.check("window-left", ["RevokedCannotOperate"], RemovalClosesWindow="FALSE")
        self.assertEqual(result.verdict, "violated")
        self.assertEqual(result.trace[-1].action, "RemoveGuest")


if __name__ == "__main__":
    unittest.main()
