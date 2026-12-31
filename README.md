<a id="background-ui-workflow-let-ai-work-without-taking-over-your-desktop"></a>
# Background UI Workflow

[简体中文](README.zh-CN.md) · [Design rationale](README.en.md) · [Skill instructions](SKILL.md) · [Regression tests](scripts/core/test_locator.py)

**A preview paused, but the Pause button never sent a reply. Should an agent press it again?** This offline simulator lets you test that decision with browser elements (DOM) and desktop accessibility controls (AX). It shows how to find one control in the intended window, verify what changed and stop when an action might already have taken effect.

The included skill works on **simulated controls only**. It cannot open a browser, operate a real app or access an account.

## What a successful run looks like

Run these commands at the repository root with Python 3.10 or later. The standard library is enough. No sign-in, network, accessibility permission, model calls or paid quota are needed.

```sh
python3 scripts/background_ui.py status
python3 scripts/background_ui.py demo
python3 scripts/background_ui.py self-test
```

1. `status` reports `offline-only`, an empty `live_adapters` list and `live_actions_allowed=false`.
2. `demo` takes a built-in preview that starts closed. It prints two JSON lines, one each for `dom` and `ax`. Both should verify the route `closed → ready → playing → paused`.
3. `self-test` runs the regression suite. Look for `OK` and exit code `0`. The restart tests create a temporary SQLite journal for synthetic actions.

A typical DOM result is shown below. The ten observations are state reads across three actions.

```json
{"source":"simulated","surface":"dom","status":"verified","observations":10,"refreshes":0,"verified":[["closed","ready"],["ready","playing"],["playing","paused"]],"dispatch_timeouts":0}
```

<a id="example-a-lost-reply-is-not-a-failed-click"></a>
## What happens when a reply is lost?

From the repository root, run these two cases together.

```sh
cd scripts/core
python3 -B -m unittest -v test_locator.Locator.test_applied_but_reply_lost_dispatch_once test_locator.Locator.test_no_ack_no_retry_even_on_next_run
```

| Simulated event | Evidence after dispatch | Expected behavior |
| --- | --- | --- |
| Pause takes effect and the reply times out | Revision 7 said `playing`. Revision 8 says `paused`. | Verify the transition with one dispatch and one timeout on each surface. |
| Expand receives no acknowledgment and the view stays unchanged | Three checks find no newer revision. | Return `uncertain_effect`. A second run on that fixture still has only one dispatch in total. |

The tests pass when both behaviors hold. A separate [restart test](scripts/core/test_locator.py) interrupts a process after dispatch. The [synthetic journal](scripts/core/synthetic_journal.py) blocks the next runner from repeating the pending action. A live service would need its own evidence of duplicate prevention.

## What can I try today?

The [`background-ui-workflow` skill](SKILL.md) describes how to bind a task to an authorized session, window and document, select a control and check its result. The [CLI](scripts/background_ui.py) provides three offline entry points. It accepts a command name and uses fixed examples. There is no URL, account or free-form click input.

| Task | Entry point | Limit |
| --- | --- | --- |
| Check available adapters | `status` | Capability report only |
| Rehearse Expand → Play → Pause | `demo` | Built-in DOM and AX controls |
| Exercise ambiguous labels, redraws, focus safeguards, lost replies and restarts | `self-test` | Synthetic evidence, including the isolation checks |

For a skill-aware assistant, try this request.

> Use `background-ui-workflow` to run the offline preview demo. Compare the DOM and AX transitions. Explain when a missing reply must leave an action pending. Stay inside the simulator.

## How it works

[The locator](scripts/core/locator.py) starts with the intended surface, window and document. The recipe looks inside `演示 → 播放器` for a button named `展开预览`, `播放` or `暂停` and reads the status named `播放状态`.

1. **Locate one visible match.** Stop on two matching visible buttons, an overlay, a partial view, a disabled control or a change of scope.
2. **Check the current revision.** If the view changed before dispatch, the run can refresh once. Repeated changes stop the run.
3. **Act once and check the result.** Read back up to three times for a newer revision with the expected state. A timeout alone never authorizes another attempt.
4. **Check isolation separately.** The background tests use simulated evidence of a dedicated session and window, unchanged app activation, pointer and keyboard focus, and no system clipboard use. The demo by itself measures none of those properties on a real computer.

## Run the offline demo

Run `python3 scripts/background_ui.py demo` from the repository root to repeat the [example](#what-a-successful-run-looks-like). If `demo` or `self-test` cannot locate a compatible Python, the CLI returns exit code `4`. Run the command explicitly with `python3.12` or another supported interpreter.

The reserved `live` command is disabled. Its guard returns exit code `3` and the following response.

```json
{"status":"blocked","reason":"no-verified-live-background-adapter"}
```

Use an authorized service connector separately when it can perform a real task. A connector result gives no evidence about UI isolation. The skill rules out foreground takeover, coordinate clicks and system clipboard workarounds.

## Why build it?

A person may move a window while an agent is tracking a preview. A control's role, label and panel can still identify it when its coordinates have changed. Screenshots remain useful for visual judgments and interfaces without usable structure. The experiment asks whether an agent can follow a preview while the person keeps typing and switching apps.

## What must be proven before live use?

- **Observe a real tab and a desktop app.** Test authorized, low-risk tasks in each. Track app activation, keyboard focus, pointer and clipboard throughout typing, window moves and app switches. Exclude steps that interfere.
- **Complete the whole task.** Exercise layout changes, stalls and lost replies. Record wrong targets, duplicate actions and unresolved results.
- **Compare runs under the same conditions.** Use the same machine, task, account state and starting view. Report end-to-end P50 and P95, correct completion rate, errors, retries, model calls and any foreground interference. Report provider wait time separately.

The current tests establish offline behavior. Real-world speed, accuracy and uninterrupted foreground work remain unmeasured.

## Citation

Use [CITATION.cff](CITATION.cff) or GitHub’s **Cite this repository**. Include a release tag or the commit from `git rev-parse HEAD`. Link the [locator](scripts/core/locator.py) at that revision and identify the scenario you tested.
