# Background UI Workflow / 后台界面操作

An experimental alternative to screenshot-and-coordinate computer use. The goal is faster, more reliable automation that leaves your foreground work alone. This release demonstrates semantic target selection and verified state transitions on **simulated** browser and desktop controls. It does not control live apps, operate real accounts, or include a real-world performance benchmark.

这是面向截图坐标式电脑操作的实验性替代方案，目标是在不打断你前台工作的前提下提高速度和准确度。当前版本只用**模拟**浏览器和桌面控件演示语义定位和状态回读，不操作真实应用或账号，也没有真机速度对比。

## Try it / 离线试用

Run from the repository root with Python 3.10 or later. No dependencies to install. 在仓库根目录运行；需要 Python 3.10 或更高版本，不需要安装依赖。

```sh
python3 scripts/background_ui.py status
python3 scripts/background_ui.py demo
python3 scripts/background_ui.py self-test
```

[SKILL.md](SKILL.md) describes how to use the skill and when to stop. The 27 synthetic tests cover ambiguous or stale targets, missing background-isolation evidence, and reconciliation after a reply is lost. Live mode rejects execution until an adapter is implemented and verified.

[SKILL.md](SKILL.md) 说明技能怎么用、什么时候该停止。27 项模拟测试覆盖目标歧义或变旧、缺少后台隔离证明，以及回执丢失后先核对、不重复执行。未实现并验证真实适配器前，实时模式会拒绝操作。
