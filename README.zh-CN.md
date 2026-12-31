# 后台界面操作

[English](README.md) · [英文设计说明](README.en.md) · [技能说明](SKILL.md) · [回归测试](scripts/core/test_locator.py)

**预览已经暂停，但操作回执丢了，助手该再按一次暂停吗？** 这个离线模拟器能在网页元素（DOM）和桌面辅助功能控件（AX）上重现这种情况。你可以检查助手如何在指定窗口找到唯一控件、确认变化，以及何时该停下来等待核实。

当前技能**只操作模拟控件**，无法打开浏览器、操作真实应用或访问账号。

## 怎样判断运行成功

在仓库根目录使用 Python 3.10 或更高版本。只需标准库，无需登录、联网、辅助功能授权、模型调用或付费额度。

```sh
python3 scripts/background_ui.py status
python3 scripts/background_ui.py demo
python3 scripts/background_ui.py self-test
```

1. `status` 返回 `offline-only`，`live_adapters` 为空，`live_actions_allowed=false`。
2. `demo` 使用内置的预览窗口，初始状态为收起。输出两行 JSON，分别对应 `dom` 和 `ax`。两行都应核实 `closed → ready → playing → paused`。
3. `self-test` 跑完整套回归测试，通过时末尾显示 `OK`，退出码为 `0`。重启测试会用临时 SQLite 文件记录模拟操作。

下面是 DOM 演示的一行输出。10 次观察是三次操作期间读取界面状态的次数。

```json
{"source":"simulated","surface":"dom","status":"verified","observations":10,"refreshes":0,"verified":[["closed","ready"],["ready","playing"],["playing","paused"]],"dispatch_timeouts":0}
```

## 回执丢失后怎么判断

在仓库根目录开始，单独跑下面两个用例。

```sh
cd scripts/core
python3 -B -m unittest -v test_locator.Locator.test_applied_but_reply_lost_dispatch_once test_locator.Locator.test_no_ack_no_retry_even_on_next_run
```

| 模拟事件 | 发出操作后看到了什么 | 预期行为 |
| --- | --- | --- |
| 暂停已生效，回执超时 | 第 7 版界面为 `playing`，第 8 版变成 `paused` | 两种界面各发出一次操作，记录一次超时，确认暂停成功 |
| 展开预览后没有回执，界面也不变 | 连读三次仍未发现更新的界面 | 返回 `uncertain_effect`。在同一个模拟对象上重跑，两轮合计只发出一次操作 |

两种处理都符合预期时，测试才会通过。另一个[重启用例](scripts/core/test_locator.py)在操作发出后中断进程，[模拟日志](scripts/core/synthetic_journal.py)会阻止新进程重复执行这次待核操作。真实服务的防重效果仍需独立验证。

## 现在能试什么？

[`background-ui-workflow` 技能](SKILL.md)说明如何绑定已授权的会话、窗口和文档，选定控件并核实结果。[命令行程序](scripts/background_ui.py)提供三个离线入口，接收命令名并使用内置样例，不能传入网址、账号或任意点击指令。

| 任务 | 入口 | 范围 |
| --- | --- | --- |
| 查可用适配器 | `status` | 只读能力清单 |
| 演练展开预览、播放、暂停 | `demo` | 内置 DOM 和 AX 控件 |
| 检查重名控件、重绘、焦点保护、丢回执和进程重启 | `self-test` | 包括后台隔离在内的证据均为模拟数据 |

支持技能的助手可用下面的请求。

> 用 `background-ui-workflow` 跑离线预览，对照 DOM 和 AX 的状态变化。说明丢回执后何时要把操作留作待核。全程只使用模拟器。

## 它怎么做

[定位代码](scripts/core/locator.py)先核对界面类型、窗口和文档。固定流程在「演示 → 播放器」里寻找「展开预览」「播放」或「暂停」按钮，并读取「播放状态」。

1. **只选一个可见目标。** 两个可见按钮同时匹配、存在遮挡、界面不完整、控件停用或范围改变时都停下。
2. **复核当前版本。** 发出操作前遇到界面变化，整轮最多重新定位一次。反复变化就停止。
3. **只执行一次，回读结果。** 最多再观察三次，寻找状态符合预期的新版本。超时本身不能作为重发依据。
4. **单独核对后台隔离。** 测试模拟专用会话和窗口，核对当前应用、指针、键盘焦点不变且不使用系统剪贴板。演示没有在真实电脑上测量这些变化。

## 一分钟离线试跑

回到仓库根目录运行 `python3 scripts/background_ui.py demo` 可重现[上面的示例](#怎样判断运行成功)。若 `demo` 或 `self-test` 找不到兼容的 Python，程序返回退出码 `4`。可显式改用 `python3.12` 或其他受支持的解释器。

保留的 `live` 命令已停用。程序会以退出码 `3` 拒绝运行并给出下列结果。

```json
{"status":"blocked","reason":"no-verified-live-background-adapter"}
```

实际任务若有已授权的服务连接器可以完成，可单独走连接器。连接器结果无法证明后台界面隔离有效。技能禁止切到前台、按屏幕坐标兜底或借系统剪贴板传值。

## 为什么做这个

助手跟踪预览时，用户可能正在移动窗口。即使控件坐标改变，角色、名称和所在面板仍可能帮助手找到它。判断图像或处理缺少可用结构的界面时，截图依然有用。这个实验要验证用户能否一边打字、切换应用，一边让助手跟进预览。

## 走向真机的门槛

- **实测浏览器标签页和桌面应用。** 分别做已授权、低风险的操作。用户打字、移动窗口、切换应用时，全程记录前台应用、键盘焦点、指针和剪贴板。干扰用户的步骤不能列入支持范围。
- **完整走完任务。** 覆盖布局变化、卡顿和丢回执。记录误操作、重复执行及尚未核实的结果。
- **同条件对照。** 固定设备、任务、账号状态和初始界面。报告端到端耗时 P50、P95、正确完成率、错误、重试、模型调用次数和每次前台干扰。平台等待时间单独列出。

当前结果覆盖离线行为。真实速度、准确率和用户能否全程正常操作仍待验证。

## 引用

使用 [CITATION.cff](CITATION.cff) 或 GitHub 的 **Cite this repository**。附上发布标签或 `git rev-parse HEAD` 返回的提交号。引用结果请链接到对应版本的[定位代码](scripts/core/locator.py)并说明测试场景。
