<a id="background-ui-workflow-let-ai-work-without-taking-over-your-desktop"></a>
# Background UI Workflow

**Background UI tests whether an AI assistant can operate a website or desktop app without interrupting your work.** Its offline simulator checks both the result of the action and whether your keyboard focus stayed put.

[简体中文](README.zh-CN.md) · [Six example results](examples/pause.jsonl) · [Agent skill](SKILL.md) · [Design notes](README.en.md)

| What goes wrong | What the simulator checks |
| --- | --- |
| The preview pauses, but you lose a few keystrokes. | Did the player take focus even briefly before switching back to the editor? |
| Two controls have the same name, or a button has moved. | Look for a single usable control by its role, name and location in the interface. Stop if the target is ambiguous. |
| The button gives no reply. Clicking again could undo the pause. | Check the player state before retrying. Leave an uncertain result unresolved. |

**Finding blocked tasks after a layout change.** On a project dashboard, an 87-pixel shift put **In progress** where **Blocked** had been. A separate test replayed one dashboard snapshot in headless Chrome using an earlier version of the [locator](scripts/core/locator.py).

Across the same seven cases, the original viewport coordinates pointed to **Blocked** in **4/7** (checked without clicking). Matching the panel, button role and label found it in **7/7**. Each time, one click returned exactly the two expected task IDs. The test observed browser tabs only.

**Offline focus demo.** In both [simulated `restored` cases](examples/pause.jsonl), the editor was active at the start and finish. Checking just those moments caught **0/2** interruptions. Checking the [full sequence](scripts/core/reply_demo.py) caught **2/2**.

**Current scope** — The [offline demo](scripts/background_ui.py) simulates web and desktop controls. Live browser and desktop operation still needs device testing. [How accessible roles work](https://www.w3.org/TR/wai-aria-1.2/)

From the repository root, use Python 3.10 or newer. The standard library is enough.

```sh
python3 scripts/background_ui.py compare
```

The player starts at `playing`. Its reply to Pause times out in every case. Read the three rows for simulated web controls (`dom`), then the same three for desktop accessibility controls (`ax`).

| What happened | Foreground history | First result | On the next run |
| --- | --- | --- | --- |
| A newer view confirms Pause | Editor throughout | `verified` | Already paused |
| Three checks find no change | Editor throughout | `uncertain_effect` | Still pending |
| Pause took effect during a focus switch | Editor → player → editor | `background_not_verified` | Still pending |

Every row should show `total_dispatches: 1` across both runs. In the third case the editor came back, but typing could have gone to the player during the switch. **All six examples are synthetic.** The program has no live adapter and never opens a real browser, controls an app or signs in.

<a id="what-a-successful-run-looks-like"></a>
## Try the full preview

```sh
python3 scripts/background_ui.py status
python3 scripts/background_ui.py demo
```

`status` reports `offline-only`, `live_adapters: []` and `live_actions_allowed: false`. The [demo](scripts/core/locator.py) starts with the preview closed and prints a result for each surface. Each should show ten observations and three verified transitions.

```text
closed → ready → playing → paused
```

The demo checks player state. The [comparison](scripts/core/reply_demo.py) also supplies a synthetic history of which window was active. A real adapter would need an independent record spanning each step. Matching screenshots at the beginning and end leave the interval unknown.

<a id="what-can-i-try-today"></a>
## Give the exercise to an agent

Use [`background-ui-workflow`](SKILL.md) with an assistant that can read local files and run Python.

> Run the offline preview and comparison. For each surface, tell me which pauses you can verify, when typing could have been interrupted and how many actions were sent. Leave unresolved actions pending.

The [CLI](scripts/background_ui.py) takes a command name. It accepts no URLs, credentials, screenshots or click coordinates. It needs no network access, accessibility permissions, model calls or paid quota. The reserved `live` command is blocked with exit code 3. If a supported Python cannot be found, the examples exit with code 4. Try `python3.11` explicitly.

<a id="example-a-lost-reply-is-not-a-failed-click"></a>
<a id="what-happens-when-a-reply-is-lost"></a>
<a id="how-it-works"></a>
## How the decision works

1. The locator binds a surface, window and document. In the `演示 → 播放器` panel it finds a unique visible button named `展开预览`, `播放` or `暂停` and a status named `播放状态`. It stops on ambiguity, obstruction, missing context or disabled controls.
2. A redraw before dispatch allows one refresh. After dispatch the locator reads up to three times for a newer revision with the expected state. A lost reply alone leaves no basis for a second press.
3. Background checks also require a dedicated session and window, preserved app activation, keyboard focus and pointer, and no system clipboard use. In `restored` the first check after Pause fails, so the simulator withholds confirmation.
4. A separate [SQLite journal](scripts/core/synthetic_journal.py) protects the simulated restart case. The comparison uses the same in-memory player twice. Cross-process recovery has its own [test](scripts/core/test_locator.py).

<a id="run-the-offline-demo"></a>
## Check the failure cases

```sh
python3 scripts/background_ui.py self-test
```

Look for `OK` and exit code 0. To inspect just the lost-reply decisions and restart behavior, run these cases from the repository root.

```sh
cd scripts/core
python3 -B -m unittest -v test_locator.BackgroundTests.test_restoring_the_editor_does_not_clear_interruption test_locator.Locator.test_applied_but_reply_lost_dispatch_once test_locator.Locator.test_no_ack_no_retry_even_on_next_run test_locator.JournalTests.test_process_ends_after_action_and_pending_blocks_new_runner
```

<a id="why-build-it"></a>
## What must be proven before live use?

Use low-risk, authorized work in a real browser and a desktop app. Track foreground changes, pointer, keyboard focus and clipboard use throughout each action. Test redraws, interrupted replies and duplicate prevention. For a speed comparison, hold the machine, starting state and task constant, report completion, mistakes, retries and P50/P95 time, and separate provider waits. [The design notes](README.en.md) cover the comparison in detail. This project has no real-world speed or isolation results.

## Citation

Use [CITATION.cff](CITATION.cff) and include the [release](https://github.com/lilinping/background-ui-workflow/releases) or commit from `git rev-parse HEAD`, the command and the scenario you ran.
