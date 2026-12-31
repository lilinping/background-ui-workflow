<a id="background-ui-workflow-let-ai-work-without-taking-over-your-desktop"></a>
# Background UI Workflow

**Background UI helps developers test whether an AI assistant can work in a website or desktop app without interrupting someone who is typing.** A screenshot can miss a button that moves or a window that briefly takes the keyboard away.

[简体中文](README.zh-CN.md) · [Run the offline simulator](scripts/background_ui.py) · [Six example results](examples/pause.jsonl) · [Agent skill](SKILL.md) · [Design notes](README.en.md)

**Open the [SpeakGo lesson](https://eng.speak-go.com/learn/videos/bilibili-bv1h9s36aeg5?trial=adult).** Could an assistant get the first question ready in a background tab while you keep editing a script? It needs to find the right browser window even when another one has the same title, URL and buttons.

- Match the button’s [role and name](https://www.w3.org/TR/wai-aria-1.2/) inside the assigned window and panel. Stop if two controls match or something covers the target.
- Read the page state after each action. If the result is uncertain, look again before deciding whether to retry.
- Track focus throughout the task. Even a brief switch and immediate return can redirect a keystroke.

We adapted an earlier version of Background UI to replay an offline build of that lesson in headless Chrome. **Across 31 runs, no click went to the lookalike window.** In a separate run, the editor received all 28 characters in order while the other tab reached the blank first question. The test left the answer empty.

The regular and guarded paths each finished **10/10** normal runs. The extra checks raised median time from **142.91 ms to 221.88 ms**. The test observed browser tabs only. The public lesson is for viewing. The [Python simulator](scripts/background_ui.py) below runs offline with simulated controls and has no access to live apps or accounts.

**Finding blocked tasks after a layout change.** On a project dashboard, an 87-pixel shift put **In progress** where **Blocked** had been. A separate headless Chrome test replayed the same dashboard snapshot with an earlier version of the [locator](scripts/core/locator.py).

The original coordinates pointed to **Blocked** in **4/7** cases, checked without clicking. In the same seven cases, matching the panel, role and label found **Blocked** in **7/7**. A single click in each case returned exactly the two expected task IDs. This test observed only the browser tabs. The dashboard is separate from the simulator.

**Offline focus demo.** In both [simulated `restored` cases](examples/pause.jsonl), the editor was active at the start and finish. Checking just those moments caught **0/2** interruptions. Checking the [full sequence](scripts/core/reply_demo.py) caught **2/2**.

From the repository root, use Python 3.10 or newer. The standard library is enough.

```sh
python3 scripts/background_ui.py compare
```

The player starts at `playing`. Each time the assistant presses Pause, the reply times out. The first three rows cover simulated web controls (`dom`). The next three repeat the exercise with desktop accessibility controls (`ax`).

| What happened | Foreground history | First result | On the next run |
| --- | --- | --- | --- |
| A newer view confirms Pause | Editor throughout | `verified` | Already paused |
| Three checks find no change | Editor throughout | `uncertain_effect` | Still pending |
| Pause took effect during a focus switch | Editor → player → editor | `background_not_verified` | Still pending |

Look for `total_dispatches: 1` in every row. Across two runs the assistant sent Pause only once. In the last case, playback stopped but the player briefly had focus. The simulator leaves the action pending because it cannot confirm uninterrupted typing. **All six examples are synthetic.**

<a id="what-a-successful-run-looks-like"></a>

## Try the full preview

```sh
python3 scripts/background_ui.py status
python3 scripts/background_ui.py demo
```

`status` reports `offline-only`, `live_adapters: []` and `live_actions_allowed: false`. The [preview demo](scripts/core/locator.py) runs once with simulated web controls and once with simulated desktop controls. Each run should show ten observations and three confirmed changes.

```text
closed → ready → playing → paused
```

Use `demo` to follow the player. Use [`compare`](scripts/core/reply_demo.py) to see which window had focus along the way. The simulator supplies that history. A real browser or desktop integration would have to collect it independently.

<a id="what-can-i-try-today"></a>
## Give the exercise to an agent

Use [`background-ui-workflow`](SKILL.md) with an assistant that can read local files and run Python.

> Run the offline preview and comparison. For each surface, tell me which pauses you can verify, when typing could have been interrupted and how many actions were sent. Leave unresolved actions pending.

The [CLI](scripts/background_ui.py) takes a command name. It accepts no URLs, credentials, screenshots or click coordinates. It needs no network access, accessibility permissions, model calls or paid quota. The reserved `live` command is blocked with exit code 3. If a supported Python cannot be found, the examples exit with code 4. Try `python3.11` explicitly.

<a id="example-a-lost-reply-is-not-a-failed-click"></a>
<a id="what-happens-when-a-reply-is-lost"></a>
<a id="how-it-works"></a>
## How the decision works

1. **Find the right player.** The simulator checks the interface type, window and document. In the demo player (`演示 → 播放器`), it looks for the playback status (`播放状态`) and a unique visible button for the next action, either `展开预览` (open preview), `播放` (play) or `暂停` (pause). Missing context, duplicate matches, a disabled button or an obstruction stops the action.
2. **Check what changed.** If the page redraws before the press, the simulator can look up the control once more. After the press, it checks up to three times for a newer view showing the expected state. A timeout alone never triggers a second press.
3. **Check for interruptions.** Each step requires a dedicated session and window, evidence that the active app, keyboard focus and pointer stayed with the user, and confirmation that the system clipboard went unused. In `restored`, the first check after Pause catches the window switch.
4. **Remember an uncertain action.** The comparison runs twice with the same player in memory. The [restart test](scripts/core/test_locator.py) checks a different risk. A new process reads a [SQLite journal](scripts/core/synthetic_journal.py) and sees that the previous process may already have sent the action.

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

A real integration would need authorized, low-risk trials in both a browser and a desktop app. The tests must track the foreground app, pointer, keyboard focus and clipboard throughout each action, including redraws and lost replies. They must also check for duplicate actions.

To test speed, use the same machine, starting state and task. Report completion, mistakes, retries, median time (P50) and time at the 95th percentile (P95). List waits for external services separately. The [design notes](README.en.md) describe the comparison. Real-world speed and uninterrupted desktop use remain unverified.

## Citation

Use [CITATION.cff](CITATION.cff) and include the [release](https://github.com/lilinping/background-ui-workflow/releases) or commit from `git rev-parse HEAD`, the command and the scenario you ran.
