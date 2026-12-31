# 后台界面操作

**Background UI 用来验证 AI 操作网页或桌面应用时，会不会抢走你的窗口或打断你打字。** 你可以在离线模拟器里同时检查两件事，助手有没有完成操作，你手上的工作有没有受影响。

[English](README.md) · [六种场景的结果](examples/pause.jsonl) · [技能说明](SKILL.md) · [设计说明](README.en.md)

| 遇到的问题 | 模拟器怎么检查 |
| --- | --- |
| 视频暂停成功，自己刚打的字却丢了 | 检查播放器中途有没有抢过焦点。即使最后切回编辑器，也能发现这次打断。 |
| 页面改版后按钮换了位置，或同时有两个同名按钮 | 按控件类型、名称和所在区域定位。找不到唯一可用的按钮就停下，避免点错。 |
| 点暂停后没反应，再点一次可能恢复播放 | 先读播放器当前状态。已经暂停就不再点击，无法确认就保留原状。 |

**页面改版后，怎样找到受阻任务？** 项目调度看板的内容下移 87 像素后，「受阻」原来的位置变成了「执行中」。一次独立测试在无头 Chrome 里重放同一份看板快照，使用了早期版本的[定位器](scripts/core/locator.py)。

同样 7 种情形，沿用页面原坐标的命中率是 **4/7**（只核位置，未按坐标点击）。按区域、按钮角色和名称重新查找，**7/7** 都找对了。每次只点一下，返回的任务编号都恰好是预期的两个。观察范围仅限浏览器标签页。

**离线焦点演示。** [模拟结果](examples/pause.jsonl)中，两条 `restored` 记录的焦点都从编辑器出发，最后又回到编辑器。只看首尾，两次打断都会漏掉。检查[全程切换记录](scripts/core/reply_demo.py)，两次都能发现。

[离线演示](scripts/background_ui.py)模拟网页和桌面控件。真实浏览器和桌面后台操作仍待真机验证。[W3C 控件角色标准](https://www.w3.org/TR/wai-aria-1.2/)

在仓库根目录运行下面这条命令。使用 Python 3.10 或更高版本，只需标准库。

```sh
python3 scripts/background_ui.py compare
```

播放器从 `playing` 开始，每次发出暂停后都等不到回执。前 3 行演练网页元素 `dom`，后 3 行演练桌面辅助功能控件 `ax`。

| 发生了什么 | 前台变化 | 第一次判断 | 再次运行 |
| --- | --- | --- | --- |
| 新画面确认已暂停 | 一直在编辑器 | `verified` | 已暂停 |
| 连读三次没有新状态 | 一直在编辑器 | `uncertain_effect` | 保留待核 |
| 暂停生效，中途切过窗口 | 编辑器 → 播放器 → 编辑器 | `background_not_verified` | 保留待核 |

每行的 `total_dispatches` 都应为 1，表示两轮合计只发出一次动作。最后一行虽然恢复了原窗口，过程中确实发生过打断。**六种结果都来自模拟控件。** 程序没有真机适配器，不能操控真实浏览器、桌面应用或账号。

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

1. 先锁定界面类型、窗口和文档。在「演示 → 播放器」区域找唯一可见的「展开预览」「播放」或「暂停」按钮，并读取「播放状态」。重名、遮挡、上下文不全或控件禁用时停止。
2. 发出动作前遇到界面刷新，可重新定位一次。动作发出后最多读取三次，需要新版本出现预期状态。仅凭回执超时不能再次按键。
3. 后台演练还要求专用会话和窗口，并核对应用激活状态、键盘焦点、指针和系统剪贴板。`restored` 在暂停后的第一次检查就发现发生过切窗，保留待核。
4. 对照演练在同一个内存播放器上运行两次。另有[跨进程测试](scripts/core/test_locator.py)，用[模拟 SQLite 记录](scripts/core/synthetic_journal.py)拦住重启后重复发出的动作。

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

在真实浏览器和桌面应用上选取已授权、低风险任务，逐步记录前台切换、指针、键盘焦点和剪贴板使用。覆盖布局变化、回执中断和重复操作。比较速度时保持机器、初始状态和任务一致，报告完成率、错误、重试及 P50/P95 耗时，单列服务等待。详见[对照设计](README.en.md)。目前没有真机速度或全程无打断的实测结果。

## 引用

按 [CITATION.cff](CITATION.cff) 引用，并附[发行版本](https://github.com/lilinping/background-ui-workflow/releases)或 `git rev-parse HEAD` 对应的提交号、运行命令和具体情境。
