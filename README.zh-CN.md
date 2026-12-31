# 后台界面操作

**你在处理自己的工作时，应该能让助手在另一个窗口办事，鼠标和键盘仍由你掌控。** Background UI 帮开发者检查助手会不会点错网页或应用、重复操作，或在中途抢走输入焦点。

**这里可以运行的是离线模拟器。** 它在本机模拟窗口、控件和焦点变化，逐步列出目标、操作次数、确认结果或停下的原因。它不连接真实桌面或账号。接入实际应用后，还要单独验证鼠标、键盘和窗口在操作全程的表现。

[English](README.md) · [打开 SpeakGo 试学页](https://eng.speak-go.com/learn/videos/bilibili-bv1h9s36aeg5?trial=adult) · [看浏览器实测范围](#在浏览器里验证过什么) · [运行离线模拟器](scripts/background_ui.py) · [六种场景的结果](examples/pause.jsonl) · [技能说明](SKILL.md) · [设计说明](README.en.md)

- 在指定窗口和区域里，按[控件类型和名称](https://www.w3.org/TR/wai-aria-1.2/)找按钮。重名或有遮挡就停下。
- 操作后再读页面状态。没收到回复时，先确认刚才有没有生效，避免重复点击。
- 全程记录键盘焦点。哪怕窗口只切走一瞬间又切回，也可能打断输入。

## 在浏览器里验证过什么？

以下结果来自早期版本接入无头 Chrome 的独立测试。观测范围限于浏览器标签页，仓库中的模拟器不包含这些页面。

| 项目 | 操作风险 | 实测结果 |
| --- | --- | --- |
| [SpeakGo 试学页](https://eng.speak-go.com/learn/videos/bilibili-bv1h9s36aeg5?trial=adult)的离线副本 | 同名窗口可能接到错误操作。 | **31 次**均未点错窗口。另一次测试中，编辑页按顺序收到 28 个字，后台进入首题，答题框仍为空。 |
| 项目看板快照 | 页面下移 **87 像素**，「受阻」的原位置变成「执行中」。 | 只检查旧坐标指向哪里，命中 **4/7**。按[区域、类型和名称定位](scripts/core/locator.py)命中 **7/7**，每次点击都返回预期的两个任务编号。 |

在试学页上，普通操作和加入检查的操作分别完成 **10/10** 次正常流程。加入检查后，从打开页面到确认结果的中位用时由 **142.91 毫秒增至 221.88 毫秒**。

**离线焦点演示。** [模拟结果](examples/pause.jsonl)中的两条 `restored` 记录，开始和结束时焦点都在编辑器。只看首尾，两次打断都会漏掉。检查[全程切换记录](scripts/core/reply_demo.py)，两次都能发现。

在仓库根目录运行下面这条命令。使用 Python 3.10 或更高版本，只需标准库。

```sh
python3 scripts/background_ui.py compare
```

播放器开始时正在播放（`playing`）。每次按暂停，回复都会超时。前 3 行模拟网页控件（`dom`），后 3 行用桌面辅助功能控件（`ax`）再演练一遍。

| 发生了什么 | 前台变化 | 第一次判断 | 再次运行 |
| --- | --- | --- | --- |
| 新画面确认已暂停 | 一直在编辑器 | `verified` | 已暂停 |
| 连读三次没有新状态 | 一直在编辑器 | `uncertain_effect` | 保留待核 |
| 暂停生效，中途切过窗口 | 编辑器 → 播放器 → 编辑器 | `background_not_verified` | 保留待核 |

每行都应显示 `total_dispatches: 1`，表示两轮合计只按了一次暂停。最后一种情况里，视频确实停了，但播放器短暂获得过焦点，所以无法确认用户打字时没受打扰。**六种结果都来自模拟控件。**

<a id="怎样判断运行成功"></a>

## 跑一遍完整预览

```sh
python3 scripts/background_ui.py status
python3 scripts/background_ui.py demo
```

`status` 返回 `offline-only`、空的 `live_adapters` 和 `live_actions_allowed: false`。[完整演示](scripts/core/locator.py)从预览收起开始，两种控件分别输出一条结果。每条应有 10 次状态读取和 3 次确认。

```text
closed → ready → playing → paused
```

`demo` 检查播放状态。[对照演练](scripts/core/reply_demo.py)还提供模拟的前台变化记录。真实环境需要独立的全程观察，只有开始和结束时的截图无法判断中间发生过什么。

<a id="现在能试什么"></a>
## 交给助手练习

支持本地文件和 Python 的助手可以按 [`background-ui-workflow`](SKILL.md) 练习。可以这样提问。

> 请离线运行预览和对照演练。分别说明两种控件中哪些暂停能确认，什么时候可能打断输入，一共发了几次动作。未核清的动作保持待核。

[命令行入口](scripts/background_ui.py)只接收命令名，无需网址、账号、截图、点击坐标、网络、辅助功能权限、模型调用或付费额度。预留的 `live` 入口停用，退出码为 3。找不到兼容的解释器时演练退出码为 4，可以明确使用 `python3.11`。

<a id="回执丢失后怎么判断"></a>
<a id="它怎么做"></a>
## 如何判断这一步能否确认

1. **找对播放器。** 先核对界面类型、窗口和文档。在「演示 → 播放器」区域找唯一可见的「展开预览」「播放」或「暂停」按钮，并读取「播放状态」。遇到重名、遮挡、控件禁用或信息不全就停下。
2. **看操作有没有生效。** 按下按钮前遇到页面刷新，可以重新找一次。按下后最多读取三次，看更新后的界面是否显示预期状态。仅凭回复超时不能再按一次。
3. **查用户有没有被打断。** 演练要求使用专门的会话和窗口，每一步都要确认前台应用、键盘焦点和鼠标指针没有变化，也没有使用系统剪贴板。`restored` 在暂停后的首次检查中就发现了切窗。
4. **重启后也能查到上次的动作。** 上面的对照演练连续使用同一个内存播放器。另有[跨进程测试](scripts/core/test_locator.py)，让新进程先查[模拟 SQLite 记录](scripts/core/synthetic_journal.py)，避免把上次可能已发出的动作再发一遍。

<a id="一分钟离线试跑"></a>
## 核对异常情况

```sh
python3 scripts/background_ui.py self-test
```

成功时末尾显示 `OK`，退出码为 0。只想看回执丢失和重启时，可以从仓库根目录执行以下命令。

```sh
cd scripts/core
python3 -B -m unittest -v test_locator.BackgroundTests.test_restoring_the_editor_does_not_clear_interruption test_locator.Locator.test_applied_but_reply_lost_dispatch_once test_locator.Locator.test_no_ack_no_retry_even_on_next_run test_locator.JournalTests.test_process_ends_after_action_and_pending_blocks_new_runner
```

<a id="为什么做这个"></a>
## 走向真机的门槛

接入真实浏览器和桌面应用前，需要用已获授权的低风险任务测试。每次操作都要全程记录前台应用、键盘焦点、鼠标指针和剪贴板使用情况，还要在页面刷新、回复中断和进程重启时检查有没有重复操作。

比较速度时，机器、起始状态和任务都要相同。记录完成率、错误、重试、耗时中位数（P50）和第 95 百分位耗时（P95），另列等待外部服务的时间。详见[对照设计](README.en.md)。目前仍缺真机速度和桌面全程无打断的证据。

## 引用

按 [CITATION.cff](CITATION.cff) 引用，并附[发行版本](https://github.com/lilinping/background-ui-workflow/releases)或 `git rev-parse HEAD` 对应的提交号、运行命令和具体情境。
