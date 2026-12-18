"""Pure offline fixture. No OS, browser, network, screenshots, model or user data."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Literal, Protocol

Surface = Literal["dom", "ax"]
Phase = Literal["closed", "ready", "playing", "paused"]
Role = Literal["button", "status", "text"]


class Stop(Exception):
    """Only fixed diagnostic codes, not page data or user-entered text."""


@dataclass(frozen=True, slots=True)
class Scope:
    surface: Surface
    window: str
    document: str  # tab/document epoch namespace; new app view = new scope


@dataclass(frozen=True, slots=True)
class BackgroundTarget:
    session: str
    scope: Scope


@dataclass(frozen=True, slots=True)
class BackgroundProof:
    """Synthetic stand-in for evidence from a trusted runtime, never page data."""
    target: BackgroundTarget
    origin: Literal["dedicated", "attached", "unknown"] = "unknown"
    dedicated_window: bool = False
    preserves_activation: bool = False
    preserves_pointer: bool = False
    preserves_keyboard_focus: bool = False
    avoids_system_clipboard: bool = False

    def permits(self, target: BackgroundTarget) -> bool:
        return (bool(target.session) and self.target == target
                and self.origin == "dedicated" and self.dedicated_window is True
                and self.preserves_activation is True and self.preserves_pointer is True
                and self.preserves_keyboard_focus is True
                and self.avoids_system_clipboard is True)


@dataclass(frozen=True, slots=True)
class Selector:
    parent: tuple[str, ...]
    role: Role
    name: str


@dataclass(frozen=True, slots=True)
class Node:
    key: int
    selector: Selector
    # A future trusted adapter must compute effective ancestor visibility,
    # enablement and overlay state. Unknown defaults to non-actionable.
    visible: bool = False
    enabled: bool = False
    unobscured: bool = False
    phase: Phase | None = None


@dataclass(frozen=True, slots=True)
class Snapshot:
    scope: Scope
    revision: int
    nodes: tuple[Node, ...]
    blocked: bool = False
    partial: bool = False


@dataclass(frozen=True, slots=True)
class Handle:
    scope: Scope
    revision: int
    node: Node


class FixtureJournal(Protocol):
    def check(self, target: BackgroundTarget) -> None: ...
    def reserve(self, target: BackgroundTarget, handle: Handle, phase: Phase) -> None: ...
    def confirm(self, target: BackgroundTarget, handle: Handle, phase: Phase) -> None: ...


class Index:
    """One index per immutable snapshot; refs expire on every revision."""
    def __init__(self, snapshot: Snapshot):
        if snapshot.scope.surface not in ("dom", "ax"):
            raise Stop("unsupported_surface")
        if snapshot.partial or snapshot.blocked:
            raise Stop("partial_or_overlay")
        self.snapshot = snapshot
        slots = defaultdict(list)
        ids = set()
        for node in snapshot.nodes:
            if node.key in ids:
                raise Stop("duplicate_key")
            ids.add(node.key)
            if node.visible is True:
                slots[node.selector].append(node)
        self._slots = dict(slots)

    def find(self, pinned: Scope, selector: Selector) -> Handle:
        if self.snapshot.scope != pinned:
            raise Stop("scope_changed")
        candidates = self._slots.get(selector, ())
        if not candidates:
            raise Stop("not_visible_or_missing")
        if len(candidates) != 1:
            raise Stop("ambiguous")
        node = candidates[0]
        if node.enabled is not True or node.unobscured is not True:
            raise Stop("not_actionable")
        return Handle(pinned, self.snapshot.revision, node)

    def check(self, handle: Handle) -> None:
        if self.snapshot.revision != handle.revision:
            raise Stop("stale")
        if self.find(handle.scope, handle.node.selector) != handle:
            raise Stop("node_changed")


PANEL = ("演示", "播放器")
STATUS = Selector(PANEL, "status", "播放状态")
# Trusted recipe, not instructions taken from a page. No general click API.
RECIPE = {
    "closed": (Selector(PANEL, "button", "展开预览"), "ready"),
    "ready": (Selector(PANEL, "button", "播放"), "playing"),
    "playing": (Selector(PANEL, "button", "暂停"), "paused"),
}


def dom_row(row: dict) -> Node:
    """Mock DOM adapter: effective state and accessible name from a trusted source."""
    role = {"button": "button", "status": "status", "text": "text"}.get(row.get("role"))
    if role is None:
        raise Stop("unsupported_role")
    return Node(row["id"], Selector(tuple(row["parents"]), role, row["accessibleName"]),
                row.get("visible") is True, row.get("disabled") is False,
                row.get("occluded") is False, row.get("state"))


def ax_row(row: dict) -> Node:
    """Mock macOS-style adapter. AX values here are synthetic, not real AX calls."""
    role = {"AXButton": "button", "AXStaticText": "status"}.get(row.get("AXRole"))
    if role is None:
        raise Stop("unsupported_role")
    return Node(row["ref"], Selector(tuple(row["path"]), role, row["AXTitle"]),
                row.get("isVisible") is True, row.get("AXEnabled") is True,
                row.get("isUnobscured") is True, row.get("AXValue"))


def fixture(scope: Scope, epoch: int = 1, phase: Phase = "closed",
            fillers: tuple[Node, ...] = ()) -> Snapshot:
    key = 10 * epoch
    if scope.surface == "dom":
        base = {"parents": ["演示", "播放器"], "visible": True, "disabled": False,
                "occluded": False}
        rows = [dict(base, id=key, role="status", accessibleName="播放状态", state=phase)]
        if phase in RECIPE:
            rows.append(dict(base, id=key + 1, role="button",
                             accessibleName=RECIPE[phase][0].name))
        nodes = tuple(map(dom_row, rows))
    elif scope.surface == "ax":
        base = {"path": ("演示", "播放器"), "AXEnabled": True,
                "isVisible": True, "isUnobscured": True}
        rows = [dict(base, ref=key, AXRole="AXStaticText", AXTitle="播放状态", AXValue=phase)]
        if phase in RECIPE:
            rows.append(dict(base, ref=key + 1, AXRole="AXButton",
                             AXTitle=RECIPE[phase][0].name))
        nodes = tuple(map(ax_row, rows))
    else:
        raise Stop("unsupported_surface")
    return Snapshot(scope, epoch, nodes + fillers)


def read_phase(index: Index, pin: Scope) -> Phase:
    phase = index.find(pin, STATUS).node.phase
    if phase not in RECIPE and phase != "paused":
        raise Stop("unsupported_state")
    return phase


class Fixture:
    """Only simulated effects; no generic browser, OS or coordinate operations."""
    def __init__(self, snapshot: Snapshot):
        self.current = snapshot
        self.dispatched = 0
        self.pending = False

    def observe(self) -> Snapshot:
        return self.current

    def attest_background(self) -> BackgroundProof | None:
        return None  # Having access to a target is not evidence of isolation.

    def dispatch(self, pin: Scope, handle: Handle, expected: Phase) -> None:
        # Check still-current state at the simulated point of dispatch.
        if self.pending:
            raise Stop("uncertain_effect")
        live = Index(self.current)
        if pin != handle.scope or pin != self.current.scope:
            raise Stop("scope_changed")
        live.check(handle)
        phase = read_phase(live, pin)
        if phase != expected or phase not in RECIPE:
            raise Stop("state_changed")
        selector, after = RECIPE[phase]
        if selector != handle.node.selector:
            raise Stop("not_allowlisted")
        self.pending = True
        self.dispatched += 1
        self._advance(after)

    def _advance(self, after: Phase) -> None:
        self.current = fixture(self.current.scope, self.current.revision + 1, after)


@dataclass
class Receipt:
    status: str = "budget_exhausted"
    observations: int = 0
    refreshes: int = 0
    verified: list[tuple[Phase, Phase]] = field(default_factory=list)
    dispatch_timeouts: int = 0


def run_background(device: Fixture, target: BackgroundTarget, *,
                   journal: FixtureJournal | None = None) -> Receipt:
    """Default for background tests: fail closed before observing or acting."""
    return run(device, target.scope, background=target, journal=journal)


def run(device: Fixture, pin: Scope, *, background: BackgroundTarget | None = None,
        journal: FixtureJournal | None = None) -> Receipt:
    """Pure simulation; never dispatch twice after uncertain effect."""
    out = Receipt()
    cached: Index | None = None

    def check_background() -> None:
        if background is None:
            return
        if background.scope != pin:
            raise Stop("background_not_verified")
        try:
            proof = device.attest_background()
        except TimeoutError:
            raise Stop("background_not_verified") from None
        if not isinstance(proof, BackgroundProof) or not proof.permits(background):
            raise Stop("background_not_verified")

    def observe() -> Index:
        nonlocal cached
        check_background()
        snap = device.observe()
        out.observations += 1
        check_background()
        if snap.scope != pin:
            raise Stop("scope_changed")
        if cached is not None:
            previous = cached.snapshot
            if snap.revision < previous.revision:
                raise Stop("regressed_revision")
            if snap.revision == previous.revision:
                if snap != previous:
                    raise Stop("revision_collision")
                return cached
        cached = Index(snap)
        return cached

    try:
        if device.pending:
            raise Stop("uncertain_effect")
        if journal is not None:
            if background is None:
                raise Stop("journal_scope_required")
            check_background()
            journal.check(background)
        for _ in range(5):  # three transitions, at most one refresh, final read
            view = observe()
            before = read_phase(view, pin)
            if out.verified and before != out.verified[-1][1]:
                raise Stop("unexpected_state")
            if before == "paused":
                out.status = "verified"
                break
            selector, expected = RECIPE[before]
            ref = view.find(pin, selector)
            live = observe()
            if live.snapshot.revision != ref.revision:
                if out.refreshes:
                    raise Stop("unstable")
                out.refreshes += 1
                continue
            live.check(ref)
            check_background()
            if journal is not None:
                journal.reserve(background, ref, before)
                # A revoked lease after reserving leaves the marker pending.
                check_background()
            try:
                device.dispatch(pin, ref, before)
            except TimeoutError:
                # The action may already have taken effect. Keep the guard even
                # if the adapter timed out before recording its own pending flag.
                device.pending = True
                out.dispatch_timeouts += 1
            # Bounded observation, NOT automatic re-execution.
            for _ in range(3):
                post = observe()
                if post.snapshot.revision > ref.revision:
                    after = read_phase(post, pin)
                    if after != expected:
                        raise Stop("wrong_postcondition")
                    if journal is not None:
                        journal.confirm(background, ref, before)
                    device.pending = False
                    out.verified.append((before, after))
                    break
            else:
                raise Stop("uncertain_effect")
    except Stop as why:
        out.status = str(why)
    except TimeoutError:
        out.status = "uncertain_effect" if device.pending else "observe_timeout"
    return out


if __name__ == "__main__":
    import json
    from dataclasses import asdict
    for route in ("dom", "ax"):
        scope = Scope(route, "fixture", "preview")
        receipt = run(Fixture(fixture(scope)), scope)
        print(json.dumps({"source": "simulated", "surface": route, **asdict(receipt)}))

