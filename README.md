# Prism-context-panel-chatgpt

提供独立的离线 Studio 首页，以及展示上下文用量的 MCP 水瓶组件。面板提供四套配色和一个可交互的 Clawd 像素伙伴。可以直接离线打开，也可以通过 MCP 工具返回给支持组件的客户端。

![license](https://img.shields.io/badge/license-GPL--3.0--only-blue)

## 作者

项目作者：[LILTJAYGOIN](https://github.com/LILTJAYGOIN)。ChatGPT 参与了移植开发、代码审查和测试。上游 Obsidian Prism 作者为 RMvdesi。

## 离线 Studio 首页

在浏览器中打开 [home.html](home.html)。侧栏可搜索、切换和新建本地会话；热力图可查看单日活动并切换统计范围；点击配额条可查看示例余量。发送的文字保存在当前浏览器，模型选项只作为本地消息标签。四种主题覆盖整个首页，输入框上方为 Clawd 与紫猫。首页使用固定演示数据，不连接 ChatGPT。

本地消息按条追加保存，多个窗口可以同时向同一会话发送。保存失败时输入框保留原文，可直接重试。旧版已保存的会话可以继续使用。草稿按当前页面中的会话分别保留，新建对话有独立草稿。关闭或刷新页面会清除未发送草稿。

首页布局参考 hero-light 展示动画，统计分区参考上游 home-studio-panel.js 和 usage-core.js。首页内联上游固定提交的 ripple-core.js 和 dual-mascot-rig.js，分别调用 mountBrandHorizonGlow 与 mountDualMascotStage。光晕和双伙伴随浏览器页面运行，无需联网。开启系统减少动态效果后光晕使用静态快照。

新建对话页采用随主题变色的玻璃面板。桌面鼠标在首页主内容区移动时，问候标题和玻璃面板作为一组随位置倾斜。输入框、伙伴与侧栏保持原位，离开主内容区后回正。减少动态效果模式下保持平面。配额区仅展示 5 小时与总量两项示例剩余比例，总量未预设重置周期。

## 水瓶组件预览

打开仓库中的 [preview.html](preview.html)，点击 **Download raw file** 保存 HTML，再用浏览器打开。下载整个仓库时，请先解压，再打开其中的 preview.html。页面自带渲染器，示例用量为 12,500 / 50,000 tokens。点击主题按钮切换配色，点击伙伴观察水面变化。

| 使用方式 | 数据来源与验证范围 |
| --- | --- |
| 离线预览 | 内置示例，已在 Windows Edge 验证。 |
| ChatGPT 对话组件 | MCP 工具接收显式提供的已用量和容量。缺少指标时显示“用量未知”。已通过本地协议与 iframe 测试，桌面端注册和实机联调待验证。 |
| Codex 回放 | 从指定线程的 App Server 事件生成 HTML 快照。实时订阅仍待开发。 |

## 在本地运行 MCP 服务

以下命令适用于 Windows PowerShell。开发验证使用 Python 3.14。服务端依赖锁定在 [requirements.txt](requirements.txt)。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python server.py
~~~

默认端点为本机的 `http://127.0.0.1:8765/mcp`。本地 stdio 客户端可改用 `python server.py --stdio`。工具 `prism_show_vial` 接受两个整数，例如 `{"used":12500,"capacity":50000}`；传入空对象时显示未知。连接远程宿主需要另行配置可访问的服务地址。

## 用 Codex 事件生成快照

回放只依赖 Python 标准库。以下命令可直接运行，输出文件名须尚未存在。

~~~powershell
'{"method":"thread/tokenUsage/updated","params":{"threadId":"demo","tokenUsage":{"last":{"totalTokens":12500},"modelContextWindow":50000}}}' | python replay.py --thread demo --output vial.html
~~~

也可用 `Get-Content events.jsonl | python replay.py --thread THREAD_ID --output vial.html` 读取已有事件。分子取目标线程最近一次调用的 `last.totalTokens`，分母取 `modelContextWindow`。事件文件可仅包含用量通知。

## 开发与验证

[widget.html](widget.html) 定义界面和宿主桥接。[panel.py](panel.py) 组装组件并解析用量。[server.py](server.py) 注册 MCP 工具和 UI 资源。服务在首次请求时缓存空模板，修改界面后需重启本地服务。

~~~powershell
.\.venv\Scripts\python -B -m unittest -v test_port test_widget_edge
.\.venv\Scripts\python -B -c "from panel import ROOT,widget,snapshot; (ROOT/'preview.html').write_text(widget(snapshot(12500,50000,'demo')),encoding='utf-8')"
~~~

首页会话回归使用 Node.js 22+ 和 Edge。在仓库根目录运行 `node --test test_home_sessions.mjs`，可验证保存失败重试、两个页面并发发送、会话草稿隔离。可通过 EDGE_PATH 指定 Edge 可执行文件。

水瓶组件浏览器用例在独立的 Edge 临时配置中运行。找不到 Windows Edge 时会跳过该用例。测试覆盖用量边界、模板转义、连续推送、重复推送、组件尺寸与外链请求。

## 上游、移植范围与许可证

本项目于 2026-12-02 独立适配，源自 RMvdesi 的 [Obsidian Prism 固定提交](https://github.com/RMvdesi/obsidian-prism/tree/bf64fdc9ced2e485b60816e334601a565e1e144b)。水瓶核心保留上游原文件，Clawd 造型复用其 16×10 点阵。四套主题、按钮反馈、伙伴动作、宿主桥接和回放工具为本项目实现。水瓶组件的样式作用于卡片，离线首页的样式覆盖整个页面。详细设计见[移植分析页](docs/prism-port-analysis.html)。

项目采用 [GPL-3.0-only](LICENSE)。原作者及第三方贡献者署名见 [NOTICE](vendor/NOTICE) 和 [THIRD_PARTY_NOTICES.md](vendor/THIRD_PARTY_NOTICES.md)。
