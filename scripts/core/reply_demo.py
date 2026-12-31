"""Three outcomes of a lost Pause reply. All events are local fixtures."""
import json

from locator import BackgroundProof, BackgroundTarget, Fixture, Scope, fixture, run_background


def compare(surface: str, scenario: str) -> dict:
    target = BackgroundTarget("preview-session", Scope(surface, "player", "preview"))
    foreground = ["editor"]

    class Preview(Fixture):
        def attest_background(self):
            # In this fixture the active window also owns keyboard focus.
            # Returning to the editor does not erase an intervening switch.
            uninterrupted = foreground == ["editor"]
            return BackgroundProof(
                target, origin="dedicated", dedicated_window=True,
                preserves_activation=uninterrupted, preserves_keyboard_focus=uninterrupted,
                preserves_pointer=True, avoids_system_clipboard=True,
            )

        def _advance(self, after):
            if scenario == "restored":
                foreground.extend(["player", "editor"])
            if scenario != "unchanged":
                super()._advance(after)
            raise TimeoutError

    device = Preview(fixture(target.scope, epoch=7, phase="playing"))
    first = run_background(device, target)
    second = run_background(device, target)
    return dict(source="simulated", surface=surface, scenario=scenario, foreground=foreground,
                status=first.status, verified=first.verified, timeouts=first.dispatch_timeouts,
                next_run=second.status, total_dispatches=device.dispatched)


if __name__ == "__main__":
    for surface in ("dom", "ax"):
        for scenario in ("paused", "unchanged", "restored"):
            print(json.dumps(compare(surface, scenario), separators=(",", ":")))
