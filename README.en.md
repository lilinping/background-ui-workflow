<a id="background-ui-workflow-let-ai-work-without-taking-over-your-desktop"></a>
# Background UI Workflow design notes

[Project home and quick start](README.md) · [简体中文](README.zh-CN.md)

**Keep using your computer while the AI works in its own tab or window.** This project is an experimental alternative to screenshot-and-coordinate automation. When a target can be located reliably from the UI structure, the agent shouldn't need to keep asking a model to inspect screenshots, find pixels, and move your pointer.

**What we're working toward:** You're writing code or editing a document while the AI tracks a preview task in another tab. You keep typing, switching apps, or moving your editor. The AI checks its own tab, plays and pauses the preview, then tells you whether it finished. Your window stays in front, your pointer and keyboard stay yours, and your system clipboard stays unchanged.

**That's the target, not a feature of this release.** Today's public prototype rehearses the workflow with simulated browser and desktop controls. It does not open a browser, control a live client, or provide real-world speed benchmarks.

## Why build it?

Screenshot-and-coordinate workflows can click the wrong place after a window moves, a layout changes, or a person takes the mouse. Repeated screenshot and vision calls can also add latency. Screenshots are useful for visual tasks and interfaces with no usable structure. Some computer-use tools already offer structured page access, too. What we want to test is whether **supported tasks can be completed more reliably and quickly while you keep working**. Without usable UI structure or evidence that a step can run without interference, it should stop rather than take over the foreground.

## How it works

```text
Pin the task to its tab or window
      |
      v
Read state -> Find one target -> Perform one action -> Verify the result
      ^                                                       |
      +--------------------- Continue only after verification -+
           Uncertain result? Check again; don't issue it again.
```

- **Find controls, not pixels.** For example: “the only enabled Play button inside Preview in this tab,” not “click at `(824, 516)`.” Match the original window or tab, then the area, role, label, and state.
- **Stop on ambiguity.** Two identical controls in the same area, an obscured or disabled target, a stale reference, or a changed task scope are not invitations to guess. If no action has been issued yet, a fresh observation can resolve the target.
- **Require evidence that the foreground stays yours.** A live adapter must act only within the task's surface, without stealing app or keyboard focus, moving the system pointer, or using the global clipboard to pass data. A hidden window alone proves none of that.
- **Check the outcome, not just the click.** A successful Play step means the preview is playing. If the action's response times out, read back its state before making any further decision. If the result is unclear, leave it pending rather than issue the same action. The restart test covers this behavior in the simulator; it is not proof of exactly-once effects in a live service.

## Does restoring focus count as uninterrupted work?

Run `python3 scripts/background_ui.py compare` and open the [six sample records](examples/pause.jsonl). In the `restored` case the simulated history contains an interval with the player in front, even though the editor was active at both endpoints. The first result is `background_not_verified`. The action stays pending on the next run. A real adapter would need to observe the whole interval to make this distinction.

## What can I try today?

| You can | You can't yet |
| --- | --- |
| Run the same Expand → Play → Pause workflow against mock web elements (DOM) and mock desktop accessibility controls (AX) | Control a real browser, desktop app, website, or account |
| Check ambiguous targets, stale references, lost replies, and duplicate prevention after a simulated restart | Demonstrate no foreground interference on a real computer, or claim a speed or accuracy advantage |
| Inspect status, run the demo, and run the regression tests independently | Fall back to coordinates, foreground takeover, or repeated submissions when a step isn't supported |

## Run the offline demo

Run these commands from the repository root. Use Python 3.10 or later. No packages to install, network, sign-in, accessibility permission, model calls, or paid quota are required. The demo makes no submissions and touches no accounts.

```sh
python3 scripts/background_ui.py demo
python3 scripts/background_ui.py self-test
```

The first command prints two JSON records with surface values `dom` and `ax`. Each is labeled `source: simulated` and `status: verified`, and shows three verified transitions: `closed → ready → playing → paused`. Here's one actual record:

```json
{"source": "simulated", "surface": "dom", "status": "verified", "observations": 10, "refreshes": 0, "verified": [["closed", "ready"], ["ready", "playing"], ["playing", "paused"]], "dispatch_timeouts": 0}
```

The test command exits with code **0** on success and ends with:

```text
OK
```

Run `python3 scripts/background_ui.py status` to confirm the mode is `offline-only` and the list of `live_adapters` is empty. Calling `live` intentionally exits with code **3** and prints this response. It does not start anything in the background:

```json
{"status":"blocked","reason":"no-verified-live-background-adapter"}
```

See [SKILL.md](SKILL.md) for the skill's scope and stop conditions.

## What must be proven before live use?

1. **Validate two real surfaces first.** Begin with low-risk, authorized steps in a dedicated browser tab and a desktop client. Observe app activation, keyboard focus, pointer activity, and the clipboard from start to finish while someone types, moves windows, and switches apps in the foreground. Any step that interferes stays unsupported.
2. **Test full workflows and failures.** Verify that layout changes, stalls, and lost acknowledgments don't cause wrong targets or duplicate submissions. One successful button press is not enough; provider wait time is not locator performance.
3. **Run a paired A/B comparison.** Use the same machine, starting state, and task, comparing against the existing method. Report end-to-end P50/P95 latency, correct completion rate, wrong actions, retries, and model calls. Separate provider wait time and report every instance of foreground interference. Publish results for what was actually tested before making any replacement or speed claims.

We do not claim to replace general-purpose Computer Use today. This release makes the offline workflow reproducible.
