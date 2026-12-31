<a id="background-ui-workflow-let-ai-work-without-taking-over-your-desktop"></a>
# Background UI Workflow

**Background UI is a skill for developers building assistants that work in a browser or desktop app while you keep typing in another window.** We built it because a button can move after a screenshot, and even a brief window switch can send your text to the wrong place.

**[Open the SpeakGo English lesson](https://eng.speak-go.com/learn/videos/bilibili-bv1h9s36aeg5?trial=adult).** We connected an early version to Chrome and tested an offline copy of this page. The assistant opened the first question in a background tab. The editor received all **28 characters in order**, and the answer field stayed empty.

**What you can run here.** The public Python simulator lets you test how the assistant chooses a control, handles a lost reply and detects a focus change. It reports what changed, how many actions it sent and what remains uncertain. It cannot control live apps or access accounts.

[简体中文](README.zh-CN.md) · [Run the simulator](#run-the-simulator) · [Browser results](#what-did-the-browser-tests-cover) · [Agent skill](SKILL.md) · [Design notes](README.en.md)

## How it protects your work

- **Keep typing in the right window.** Track keyboard focus throughout the action. A brief switch still counts as an interruption even if focus returns.
- **Find the right button after a layout change.** Look up the control by [role and name](https://www.w3.org/TR/wai-aria-1.2/) inside the assigned window and panel. Stop if the target is ambiguous or covered.
- **Avoid a second click.** Read the new page state after an action. If a reply is lost, check the original result before considering a retry. Leave an uncertain action pending, even after a restart.

## What did the browser tests cover?

The early integration used headless Chrome. It observed tabs inside the browser. The tests did not track every desktop window, the system pointer or the clipboard.

| Test | Result |
| --- | --- |
| SpeakGo lesson with two identical windows | In 31 runs, no click went to the wrong window. The 28-character typing test ran separately. |
| SpeakGo lesson under normal conditions | Both methods completed 10/10 runs. Adding checks raised the median time to open the page and confirm the result from 142.91 ms to 221.88 ms. |
| Dashboard after an 87-pixel shift | The old coordinates pointed to *Blocked* in 4/7 cases, checked without clicking. The [locator](scripts/core/locator.py) found *Blocked* in 7/7 by panel, role and name. Each click returned the two expected task IDs. |

## Run the simulator

From the repository root, use Python 3.10 or newer. The standard library is enough.

```sh
python3 scripts/background_ui.py compare
```

The [comparison](scripts/background_ui.py) simulates a missing reply after pressing Pause. It tries each case with web controls (`dom`) and desktop accessibility controls (`ax`).

| What happened | Foreground history | First result | On the next run |
| --- | --- | --- | --- |
| A newer view confirms Pause | Editor throughout | `verified` | Already paused |
| Three checks find no change | Editor throughout | `uncertain_effect` | Still pending |
| Pause took effect during a focus switch | Editor → player → editor | `background_not_verified` | Still pending |

Each row shows `total_dispatches: 1` across both runs. In two of the [six simulated cases](examples/pause.jsonl), focus switched away and came back (`restored`). Checking only the start and end caught 0/2 interruptions. Reading the [full sequence](scripts/core/reply_demo.py) caught 2/2.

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

Use `demo` to follow the player state and `compare` to inspect the simulated focus history.

<a id="what-can-i-try-today"></a>
## Give the exercise to an agent

Use [`background-ui-workflow`](SKILL.md) with an assistant that can read local files and run Python.

> Run the offline preview and comparison. For each surface, tell me which pauses you can verify, when typing could have been interrupted and how many actions were sent. Leave unresolved actions pending.

The [CLI](scripts/background_ui.py) takes a command name. It accepts no URLs, credentials, screenshots or click coordinates. It needs no network access, accessibility permissions, model calls or paid quota. The reserved `live` command is blocked with exit code 3. If a supported Python cannot be found, the examples exit with code 4. Try `python3.11` explicitly.

<a id="example-a-lost-reply-is-not-a-failed-click"></a>
<a id="what-happens-when-a-reply-is-lost"></a>
<a id="how-it-works"></a>
## How the decision works

1. In the demo panel (`演示 → 播放器`), the simulator reads the player status (`播放状态`) and finds a unique enabled control for opening the preview (`展开预览`), playing (`播放`) or pausing (`暂停`).
2. A redraw before a click allows one new lookup. After a click, the simulator checks up to three times for a newer view showing the expected state.
3. The simulator judges the action and the interruption separately. A pause can succeed while the player briefly takes keyboard focus.
4. The comparison uses the same player in memory across both runs. In a separate [restart test](scripts/core/test_locator.py), a new process reads a [SQLite journal](scripts/core/synthetic_journal.py) to avoid repeating an action that may have taken effect.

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
