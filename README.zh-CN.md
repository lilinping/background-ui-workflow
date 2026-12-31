# 后台界面操作

**Background UI 是一项给开发者用的 AI 后台操作技能，目标是让你照常打字、用鼠标，助手在指定的网页或应用窗口里办事。** 页面一变，照着旧截图点就可能点错。哪怕窗口只抢走一瞬间的焦点，你打的字也可能落到别处。

**[打开 SpeakGo《只有一块饼干》试学页](https://eng.speak-go.com/learn/videos/bilibili-bv1h9s36aeg5?trial=adult)**　我们把早期版本接入 Chrome，在试学页的离线副本上实测。助手在后台打开第一题，前台编辑页按顺序收到了**全部 28 个字**，答题框仍是空的。

**这里能直接运行的是 Python 离线模拟器。** 你可以看助手怎样找按钮、处理回复超时、发现焦点被抢。输出会告诉你操作是否生效、发了几次、哪一步还不能确认。模拟器不能操控真实应用或访问账号。

[English](README.md) · [运行模拟器](#运行模拟器) · [浏览器实测](#在浏览器里验证过什么) · [技能说明](SKILL.md) · [设计说明](README.en.md)

## 它怎样避免打断你

- **让输入留在原窗口。** 全程跟踪键盘焦点。窗口中途切走又切回，也算打断。
- **页面变了仍能找对按钮。** 在指定窗口和区域里，按[控件类型和名称](https://www.w3.org/TR/wai-aria-1.2/)重新查找。重名或有遮挡就停下。
- **回复丢了也不重复点击。** 操作后再读页面状态。超时先查原操作有没有生效，不能确认就保留待核，重启后也不贸然重试。

## 在浏览器里验证过什么？

早期版本接入无头 Chrome 做了以下测试。观察范围限于浏览器标签页，没有覆盖整个桌面、系统鼠标和剪贴板。

| 场景 | 结果 |
| --- | --- |
| SpeakGo 试学页有两个同名窗口 | 31 次都没点错窗口。连续输入 28 个字的测试单独进行。 |
| SpeakGo 正常进入试学页 | 普通操作和增加检查后分别完成 10/10 次。从打开到确认结果的中位用时由 142.91 毫秒增至 221.88 毫秒。 |
| 看板内容下移 87 像素 | 只看旧坐标指向哪个按钮，「受阻」命中 4/7。按[区域、类型和名称定位](scripts/core/locator.py)命中 7/7，每次点击都返回预期的两个任务编号。 |

## 运行模拟器

在仓库根目录运行下面的命令。需要 Python 3.10 或更高版本，只用标准库。

```sh
python3 scripts/background_ui.py compare
```

[对照演练](scripts/background_ui.py)模拟按下暂停后没有收到回复。网页控件（`dom`）和桌面辅助功能控件（`ax`）各跑三种情形。

| 发生了什么 | 前台变化 | 第一次判断 | 再次运行 |
| --- | --- | --- | --- |
| 新画面确认已暂停 | 一直在编辑器 | `verified` | 已暂停 |
| 连读三次没有新状态 | 一直在编辑器 | `uncertain_effect` | 保留待核 |
| 暂停生效，中途切过窗口 | 编辑器 → 播放器 → 编辑器 | `background_not_verified` | 保留待核 |

每行的 `total_dispatches: 1` 表示两轮合计只按了一次暂停。[六条模拟记录](examples/pause.jsonl)里有两条 `restored`，焦点中途切走又切回。只看首尾会漏掉两次打断，[跟踪全程](scripts/core/reply_demo.py)则两次都能发现。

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

`demo` 展示播放状态。`compare` 另外显示模拟的焦点变化。

<a id="现在能试什么"></a>
## 交给助手练习

支持本地文件和 Python 的助手可以按 [`background-ui-workflow`](SKILL.md) 练习。

> 请离线运行预览和对照演练。分别说明两种控件中哪些暂停能确认，什么时候可能打断输入，一共发了几次动作。未核清的动作保持待核。

[命令行入口](scripts/background_ui.py)只接收命令名，无需网址、账号、截图、点击坐标、网络、辅助功能权限、模型调用或付费额度。预留的 `live` 入口停用，退出码为 3。找不到兼容的解释器时演练退出码为 4，可以明确使用 `python3.11`。

<a id="回执丢失后怎么判断"></a>
<a id="它怎么做"></a>
## 如何判断这一步能否确认

1. 在「演示 → 播放器」区域读「播放状态」，并查找唯一可用的「展开预览」「播放」或「暂停」按钮。
2. 点击前页面刷新，可以重新定位一次。点击后最多读取三次，只有更新后的界面符合预期才确认生效。
3. 模拟器分别判断操作结果和前台是否受干扰。暂停成功但播放器曾抢过焦点，仍然不能算后台操作成功。
4. `compare` 连续使用同一个内存播放器。另有[重启测试](scripts/core/test_locator.py)，新进程先查[模拟 SQLite 记录](scripts/core/synthetic_journal.py)，避免重发一次可能已生效的操作。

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
