import unittest
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from locator import (BackgroundProof, BackgroundTarget, Fixture, Index, Node, RECIPE,
                     Scope, Selector, Stop, ax_row, dom_row, fixture, run, run_background)
from synthetic_journal import SyntheticJournal


class LostReply(Fixture):
    """Apply each action, then lose its reply. Count even rejected dispatches."""
    def __init__(self, snapshot):
        super().__init__(snapshot)
        self.calls = []
        self.readbacks = []

    def dispatch(self, pin, handle, expected):
        self.calls.append(expected)
        super().dispatch(pin, handle, expected)
        raise TimeoutError()

    def observe(self):
        if self.pending:
            self.readbacks.append(self.current.revision)
        return super().observe()


class BackgroundTests(unittest.TestCase):
    def test_restoring_the_editor_does_not_clear_interruption(self):
        from reply_demo import compare
        for surface in ("dom", "ax"):
            for scenario, status in (("paused", "verified"), ("unchanged", "uncertain_effect"),
                                     ("restored", "background_not_verified")):
                with self.subTest(surface=surface, scenario=scenario):
                    result = compare(surface, scenario)
                    self.assertEqual(result["status"], status)
                    self.assertEqual(result["foreground"], ["editor", "player", "editor"]
                                     if scenario == "restored" else ["editor"])
                    self.assertEqual(result["verified"], [("playing", "paused")]
                                     if scenario == "paused" else [])
                    self.assertEqual(result["next_run"], "verified"
                                     if scenario == "paused" else "uncertain_effect")
                    self.assertEqual((result["timeouts"], result["total_dispatches"]), (1, 1))

    def setUp(self):
        self.pin = Scope("dom", "owned-window", "original-document")
        self.target = BackgroundTarget("owned-session", self.pin)
        self.proof = BackgroundProof(self.target, origin="dedicated", dedicated_window=True,
                                     preserves_activation=True, preserves_pointer=True,
                                     preserves_keyboard_focus=True, avoids_system_clipboard=True)

    def test_clipboard_nonuse_needs_explicit_positive_proof_before_observe(self):
        for surface in ("dom", "ax"):
            pin = replace(self.pin, surface=surface)
            target = replace(self.target, scope=pin)
            previous = BackgroundProof(target, "dedicated", True, True, True, True)
            for value in (False, None, 1, "true", True):
                with self.subTest(surface=surface, value=repr(value)):
                    class Dedicated(Fixture):
                        def attest_background(me):
                            return replace(previous, avoids_system_clipboard=value)

                    device = Dedicated(fixture(pin, phase="playing"))
                    receipt = run_background(device, target)
                    if value is True:
                        self.assertEqual((receipt.status, device.dispatched), ("verified", 1))
                    else:
                        self.assertEqual((receipt.status, receipt.observations, device.dispatched),
                                         ("background_not_verified", 0, 0))
            self.assertFalse(previous.permits(target))  # Old producers supply no evidence.

    def test_only_a_matching_dedicated_session_and_window_may_act(self):
        class Dedicated(Fixture):
            def attest_background(me):
                return self.proof

        stub = Dedicated(fixture(self.pin, phase="playing"))
        self.assertEqual(run_background(stub, self.target).verified, [("playing", "paused")])
        self.assertEqual(stub.dispatched, 1)

    def test_missing_or_unsafe_evidence_cannot_even_observe(self):
        for evidence in (
            None,
            {"visible": False},  # Merely hidden does not prove isolation.
            replace(self.proof, origin="attached"),  # Even with all other flags set.
            replace(self.proof, origin="unknown"),
            replace(self.proof, dedicated_window=False),
            replace(self.proof, preserves_activation=False),
            replace(self.proof, preserves_pointer=None),
            replace(self.proof, preserves_keyboard_focus=False),
            replace(self.proof, target=replace(self.target, session="attached-session")),
            replace(self.proof, target=replace(self.target,
                                              scope=replace(self.pin, window="other"))),
            replace(self.proof, target=replace(self.target,
                                              scope=replace(self.pin, document="other"))),
        ):
            with self.subTest(evidence=evidence):
                class Unsafe(Fixture):
                    def attest_background(me):
                        return evidence

                    def observe(me):
                        self.fail("unverified session must not be read")

                    def dispatch(me, pin, handle, expected):
                        self.fail("unverified session must not be used")

                result = run_background(Unsafe(fixture(self.pin)), self.target)
                self.assertEqual((result.status, result.observations),
                                 ("background_not_verified", 0))

    def test_revoked_after_read_does_not_dispatch(self):
        class Revoked(Fixture):
            reads = 0

            def attest_background(me):
                return self.proof if me.reads < 2 else replace(self.proof, origin="attached")

            def observe(me):
                me.reads += 1
                return super().observe()

        stub = Revoked(fixture(self.pin))
        result = run_background(stub, self.target)
        self.assertEqual((result.status, result.observations, stub.dispatched),
                         ("background_not_verified", 2, 0))

    def test_lost_background_evidence_after_action_cannot_ack_or_resend(self):
        class Revoked(LostReply):
            def attest_background(me):
                if me.pending:
                    raise TimeoutError()
                return self.proof

        stub = Revoked(fixture(self.pin, phase="playing"))
        result = run_background(stub, self.target)
        self.assertEqual((result.status, result.verified), ("background_not_verified", []))
        self.assertEqual(run_background(stub, self.target).status, "uncertain_effect")
        self.assertTrue(stub.pending)
        self.assertEqual(stub.calls, ["playing"])


class JournalTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name).resolve() / "synthetic.sqlite"
        self.pin = Scope("dom", "dedicated", "preview")
        self.target = BackgroundTarget("synthetic-test", self.pin)

    def fixture(self, phase="playing"):
        proof = BackgroundProof(self.target, "dedicated", True, True, True, True, avoids_system_clipboard=True)

        class Dedicated(Fixture):
            def attest_background(self):
                return proof

        return Dedicated(fixture(self.pin, phase=phase))

    def test_process_ends_after_action_and_pending_blocks_new_runner(self):
        child = """
import os, sys
from locator import BackgroundProof, BackgroundTarget, Fixture, Scope, fixture, run_background
from synthetic_journal import SyntheticJournal
target = BackgroundTarget('synthetic-test', Scope('dom', 'dedicated', 'preview'))
class AbruptExit(Fixture):
    def attest_background(self):
        return BackgroundProof(target, 'dedicated', True, True, True, True, avoids_system_clipboard=True)
    def _advance(self, after):
        super()._advance(after)
        assert self.dispatched == 1 and self.current.nodes[0].phase == 'paused'
        os._exit(27)
run_background(AbruptExit(fixture(target.scope, phase='playing')), target,
               journal=SyntheticJournal(sys.argv[1]))
"""
        subprocess_result = subprocess.run(
            [sys.executable, "-E", "-S", "-B", "-c", child, str(self.path)], check=False,
            cwd=Path(__file__).resolve().parent, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(subprocess_result.returncode, 27, subprocess_result.stderr)
        recovered = self.fixture()  # A stale pre-action snapshot, new process/adapter instance.
        result = run_background(recovered, self.target, journal=SyntheticJournal(self.path))
        self.assertEqual((result.status, result.observations, recovered.dispatched),
                         ("uncertain_effect", 0, 0))

    def test_confirmed_step_is_not_issued_again_if_a_stale_state_returns(self):
        stub = self.fixture()
        self.assertEqual(run_background(stub, self.target,
                                        journal=SyntheticJournal(self.path)).status, "verified")
        refreshed = self.fixture()
        result = run_background(refreshed, self.target, journal=SyntheticJournal(self.path))
        self.assertEqual((result.status, refreshed.dispatched), ("already_attempted", 0))
        already_paused = self.fixture("paused")
        result = run_background(already_paused, self.target, journal=SyntheticJournal(self.path))
        self.assertEqual((result.status, already_paused.dispatched), ("verified", 0))

    def test_unavailable_journal_stops_without_read_or_dispatch(self):
        stub = self.fixture()
        result = run_background(stub, self.target, journal=SyntheticJournal(self.path.parent))
        self.assertEqual((result.status, result.observations, stub.dispatched),
                         ("journal_unavailable", 0, 0))


class Locator(unittest.TestCase):
    def setUp(self):
        self.pin = Scope("dom", "w", "d")
        self.view = fixture(self.pin)
        self.go = self.view.nodes[1]

    def outcome(self, view):
        device = Fixture(view)
        receipt = run(device, self.pin)
        self.assertEqual(device.dispatched, 0)
        return receipt.status

    def test_both_mock_adapters(self):
        for family in ("dom", "ax"):
            pin = replace(self.pin, surface=family)
            device = Fixture(fixture(pin))
            report = run(device, pin)
            self.assertEqual(report.status, "verified")
            self.assertEqual(report.verified, [("closed", "ready"), ("ready", "playing"),
                                               ("playing", "paused")])
            self.assertEqual(device.dispatched, 3)
            self.assertEqual(run(device, pin).verified, [])
            self.assertEqual(device.dispatched, 3)

    def test_same_name_cross_window_tab_and_surface(self):
        for other in (replace(self.pin, window="different"), replace(self.pin, document="other"),
                      replace(self.pin, surface="ax")):
            self.assertEqual(self.outcome(fixture(other)), "scope_changed")

    def test_reject_stale_handle(self):
        ref = Index(self.view).find(self.pin, self.go.selector)
        device = Fixture(fixture(self.pin, 2))
        with self.assertRaisesRegex(Stop, "stale"):
            device.dispatch(self.pin, ref, "closed")
        self.assertEqual(device.dispatched, 0)

    def test_no_match_substitutions(self):
        for selector in (replace(self.go.selector, name="展开预览 "),
                         replace(self.go.selector, parent=("侧边栏",)),
                         replace(self.go.selector, role="text")):
            view = replace(self.view, nodes=(self.view.nodes[0], replace(self.go, selector=selector)))
            self.assertEqual(self.outcome(view), "not_visible_or_missing")

    def test_duplicate_in_same_panel(self):
        self.assertEqual(self.outcome(fixture(self.pin, fillers=(replace(self.go, key=42),))),
                         "ambiguous")

    def test_duplicate_key(self):
        self.assertEqual(self.outcome(fixture(self.pin, fillers=(self.go,))), "duplicate_key")

    def test_excludes_other_panels_and_hidden_duplicate(self):
        other = replace(self.go, key=97, selector=replace(self.go.selector, parent=("侧边栏",)))
        view = fixture(self.pin, fillers=(other, replace(self.go, key=98, visible=False)))
        self.assertEqual(Index(view).find(self.pin, self.go.selector).node, self.go)

    def test_overlay_partial_disabled_hidden_unknown(self):
        for view in [replace(self.view, blocked=True), replace(self.view, partial=True)]:
            self.assertEqual(self.outcome(view), "partial_or_overlay")
        for change in ({"visible": False}, {"enabled": False}, {"unobscured": False},
                       {"unobscured": None}):
            view = replace(self.view, nodes=(self.view.nodes[0], replace(self.go, **change)))
            self.assertIn(self.outcome(view), ("not_actionable", "not_visible_or_missing"))

    def test_unsupported_role_and_missing_adapter_fields(self):
        for adapt, raw in [(dom_row, {"role": "button", "parents": [], "id": 8,
                                     "accessibleName": "ok"}),
                           (ax_row, {"ref": 9, "AXRole": "AXButton", "path": [], "AXTitle": "ok"})]:
            self.assertFalse(adapt(raw).visible)
            with self.assertRaisesRegex(Stop, "unsupported_role"):
                adapt({})

    def test_reject_non_recipe_action(self):
        other = replace(self.go, key=62, selector=replace(self.go.selector, name="提交"))
        device = Fixture(fixture(self.pin, fillers=(other,)))
        ref = Index(device.current).find(self.pin, other.selector)
        with self.assertRaisesRegex(Stop, "not_allowlisted"):
            device.dispatch(self.pin, ref, "closed")
        self.assertEqual(device.dispatched, 0)

    def test_one_pre_action_refresh(self):
        class Shift(Fixture):
            reads = 0
            def observe(me):
                me.reads += 1
                if me.reads == 2:
                    me.current = fixture(self.pin, 2)
                return me.current
        device = Shift(self.view)
        result = run(device, self.pin)
        self.assertEqual((result.status, result.refreshes, device.dispatched), ("verified", 1, 3))

    def test_redraw_storm_does_not_loop(self):
        class Storm(Fixture):
            def observe(me):
                me.current = fixture(self.pin, me.current.revision + 1)
                return me.current
        device = Storm(self.view)
        result = run(device, self.pin)
        self.assertEqual((result.status, result.observations, device.dispatched), ("unstable", 4, 0))

    def test_changed_window_or_collision_before_action(self):
        for switched, code in [(fixture(replace(self.pin, window="elsewhere"), 2), "scope_changed"),
                               (fixture(self.pin, 1, "ready"), "revision_collision"),
                               (fixture(self.pin, 0), "regressed_revision")]:
            class Shift(Fixture):
                def observe(me):
                    current, me.current = me.current, switched
                    return current
            device = Shift(self.view)
            self.assertEqual(run(device, self.pin).status, code)
            self.assertEqual(device.dispatched, 0)

    def test_no_ack_no_retry_even_on_next_run(self):
        class Frozen(Fixture):
            def _advance(me, after):
                pass
        device = Frozen(self.view)
        first = run(device, self.pin)
        self.assertEqual((first.status, first.observations), ("uncertain_effect", 5))
        self.assertEqual(run(device, self.pin).status, "uncertain_effect")
        self.assertEqual(device.dispatched, 1)

    def test_timeout_after_effect(self):
        # Dispatch started, but no changed snapshot is observable.
        class Timeout(Fixture):
            def _advance(me, after):
                raise TimeoutError()
        device = Timeout(self.view)
        self.assertEqual(run(device, self.pin).status, "uncertain_effect")
        self.assertEqual(run(device, self.pin).status, "uncertain_effect")
        self.assertEqual(device.dispatched, 1)

    def test_applied_but_reply_lost_dispatch_once(self):
        for family in ("dom", "ax"):
            with self.subTest(family=family):
                pin = replace(self.pin, surface=family)
                device = LostReply(fixture(pin, 7, "playing"))
                result = run(device, pin)
                self.assertEqual(device.readbacks, [8])
                self.assertEqual(result.status, "verified")
                self.assertEqual(result.verified, [("playing", "paused")])
                self.assertEqual(result.dispatch_timeouts, 1)
                self.assertFalse(device.pending)
                self.assertEqual(run(device, pin).verified, [])
                self.assertEqual(device.calls, ["playing"])
                self.assertEqual(device.dispatched, 1)

    def test_lost_replies_continue_only_with_new_evidence(self):
        device = LostReply(self.view)
        result = run(device, self.pin)
        self.assertEqual(result.status, "verified")
        self.assertEqual(device.calls, ["closed", "ready", "playing"])
        self.assertEqual(device.readbacks, [2, 3, 4])
        self.assertEqual((result.refreshes, result.dispatch_timeouts), (0, 3))

    def test_timeout_before_adapter_marks_pending_is_still_uncertain(self):
        class Unknown(Fixture):
            attempts = 0

            def dispatch(me, pin, handle, expected):
                me.attempts += 1
                raise TimeoutError()

        device = Unknown(self.view)
        result = run(device, self.pin)
        self.assertEqual((result.status, result.dispatch_timeouts), ("uncertain_effect", 1))
        self.assertEqual(run(device, self.pin).status, "uncertain_effect")
        self.assertEqual(device.attempts, 1)

    def test_lost_reply_untrusted_readback_stays_blocked(self):
        observed = fixture(self.pin, 2, "ready")
        status = observed.nodes[0]
        for reply, code in (
            (None, "uncertain_effect"),
            (self.view, "uncertain_effect"),
            (replace(observed, revision=1), "revision_collision"),
            (replace(observed, revision=0), "regressed_revision"),
            (fixture(replace(self.pin, window="other"), 2, "ready"), "scope_changed"),
            (fixture(replace(self.pin, document="other"), 2, "ready"), "scope_changed"),
            (fixture(replace(self.pin, surface="ax"), 2, "ready"), "scope_changed"),
            (replace(observed, blocked=True), "partial_or_overlay"),
            (replace(observed, partial=True), "partial_or_overlay"),
            (replace(observed, nodes=(replace(status, visible=False),)), "not_visible_or_missing"),
            (replace(observed, nodes=(status, replace(status, key=34))), "ambiguous"),
            (fixture(self.pin, 2, "paused"), "wrong_postcondition"),
        ):
            with self.subTest(code=code, reply=reply):
                class UntrustedReadback(LostReply):
                    def observe(me):
                        snap = super().observe()
                        if not me.pending:
                            return snap
                        if reply is None:
                            raise TimeoutError()
                        return reply

                device = UntrustedReadback(self.view)
                result = run(device, self.pin)
                self.assertEqual((result.status, result.verified), (code, []))
                self.assertTrue(device.pending)
                self.assertEqual(run(device, self.pin).status, "uncertain_effect")
                self.assertEqual(device.readbacks, [2] * (3 if reply is self.view else 1))
                self.assertEqual(device.calls, ["closed"])

    def test_unexpected_result(self):
        class Wrong(Fixture):
            def _advance(me, after):
                me.current = fixture(self.pin, me.current.revision + 1, "paused")
        device = Wrong(self.view)
        self.assertEqual(run(device, self.pin).status, "wrong_postcondition")
        self.assertEqual(device.dispatched, 1)
        self.assertTrue(device.pending)


if __name__ == "__main__":
    unittest.main()

