# Background UI Workflow: let AI work without taking over your desktop

[简体中文](#simplified-chinese) · English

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

## Example: a lost reply is not a failed click

Suppose a preview starts playing but the response to the Play action times out. Sending Play again might stop playback or do the wrong thing. The prototype first checks the original target's state. If it can confirm playback, it proceeds; if the state remains unclear, it leaves the action pending. Compare this with a stale reference **before** dispatch, when it can safely re-read and locate the target. The offline demo and self-test let you see these paths without handing over a mouse, a password or any browser session.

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
Ran 27 tests in …s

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

---

<a id="simplified-chinese"></a>
## 简体中文：后台界面操作

简体中文 · [English](#background-ui-workflow-let-ai-work-without-taking-over-your-desktop)

**你继续用电脑，AI 在自己的页面上做事，不抢你的鼠标和键盘。** 这是一项尝试替代截图坐标式电脑操作的实验：能可靠从界面结构读取目标时，就不用让模型反复看截图、找像素、移动光标。

**目标场景：** 你一边在编辑器里写代码，一边让 AI 在另一个标签页跟踪一份预览任务。你可以继续打字、切窗口或移动编辑器；AI 在自己的标签页里确认结果、播放预览、再暂停，最后告诉你是否完成。这个过程不应切走你正在用的窗口，不应移动鼠标、抢键盘焦点或改系统剪贴板。

**这只是我们要做到的场景，不是这个版本已能执行的操作。** 当前公开版只能在模拟的浏览器和桌面控件上演练这一流程。它不会打开浏览器，不会控制任何真实客户端，也还没有真机速度对比。

## 为什么做这个

基于截图和坐标的操作，可能因为窗口被移动、布局改变或用户接管鼠标而点错；在操作前后反复截图、识图，也会增添延迟。截图路线适合看图像或辨认没有结构的界面；有些电脑操作工具也已支持读取页面元素，并不全靠截图。我们要验证的优势是：**在已支持的场景里，定位更稳定、完成同一任务更快，而且你可以同时工作。** 没有可用结构或后台隔离证据时，该步骤应停下，而不是抢前台勉强完成。

## 它怎么做

```text
绑定任务的标签页或窗口
       ↓
读取当前状态 → 找到唯一控件 → 执行一步 → 回读结果
       ↑                                     ↓
       └──────── 结果确认后才继续下一步 ──────┘
                结果不明：只核对，不重发
```

- **按控件找，不按像素找。** 比如找「当前标签页的预览区里，唯一可用的播放按钮」，而不是点屏幕上的 `(824, 516)`。先匹配窗口/标签页范围，再匹配区域、控件类型、名称和状态。
- **不知道点谁，就不点。** 同一区域有两个同名按钮、控件已消失、被遮挡、不可用、引用过期，或任务切换出了原来范围，都不靠猜。若确认还没发出动作，可以刷新状态再定位。
- **不能证明不打扰，就不执行。** 真机适配需要证明动作只作用于任务窗口，不会抢前台、鼠标或键盘焦点，也不靠系统剪贴板传值；「窗口隐藏」本身不算证据。
- **执行结束不等于任务成功。** 例如按下播放后，还要看到预览确实处于播放中。发送后若回执超时，先读回结果；确认不了就留下待核记录，不自动重发。模拟测试检查了重启后仍能挡住同一待核动作，但这不等于真实服务已实现绝对的只执行一次。

## 现在能试什么？

| 能试 | 尚不能 |
| --- | --- |
| 用模拟 DOM（网页元素）和模拟 AX（桌面辅助功能控件）跑同一流程：展开预览 → 播放 → 暂停 | 控制真实浏览器、桌面客户端、账号或网站 |
| 验证同名目标、过期引用、结果不明、重启防重复等失败场景 | 证明现实中同时操作时不会抢焦点，或比现有工具更快、更准 |
| 独立查看状态、运行演练和测试 | 通过截图坐标、前台操作或自动重试弥补未支持的步骤 |

## 一分钟离线试跑

在仓库根目录运行。需要 Python 3.10+，不需要 `pip install`，也不用网络、登录、辅助功能授权、模型或付费额度。演练不提交任务、不操作账号。

```sh
python3 scripts/background_ui.py demo
python3 scripts/background_ui.py self-test
```

第一条分别输出 `surface: dom` 和 `surface: ax` 的两行 JSON，均标记为 `source: simulated`、`status: verified`。每行核对三个状态变化：`closed → ready → playing → paused`。下面是其中一行实际输出：

```json
{"source": "simulated", "surface": "dom", "status": "verified", "observations": 10, "refreshes": 0, "verified": [["closed", "ready"], ["ready", "playing"], ["playing", "paused"]], "dispatch_timeouts": 0}
```

第二条通过时退出码为 **0**，结尾是：

```text
Ran 27 tests in …s

OK
```

还可以用 `python3 scripts/background_ui.py status` 确认当前模式是 `offline-only`、没有任何 `live_adapters`。直接调用 `live` 会输出以下结果并以退出码 **3** 结束，表示主动拒绝，不是后台已经启动：

```json
{"status":"blocked","reason":"no-verified-live-background-adapter"}
```

技能的调用范围和停止条件见 [SKILL.md](SKILL.md)。

## 走向真机的门槛

1. **先验证两条路线。** 对授权的独立浏览器标签页和一个桌面客户端分别验证低风险操作。用户同时在前台打字、移动/切换窗口；从任务开始到结束观察前台应用、键盘焦点、鼠标和剪贴板是否受影响。做不到就不纳入后台支持。
2. **再测连续任务和异常。** 要在界面变化、卡顿、回执丢失时不误点、不重复发送；不能只测一个按钮成功，更不能把平台等待时间当成定位性能。
3. **用同一任务做 A/B。** 同一台机器、同一初始状态、同一目标，对照现有操作方式；报告端到端耗时 P50/P95（中位和较慢一档）、正确完成率、误操作、重试和模型调用次数。另列平台等待时间，记录任何前台干扰。只有这些结果公布后，才能说哪类任务可以替代、快了多少。

当前不宣称已替代通用 Computer Use；这个公开版先证明流程能离线复现。
