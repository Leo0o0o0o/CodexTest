# AI Car Modification Agent

一个命令行 AI agent：用户输入车型、用途、预算、驾驶场景和偏好后，程序调用 OpenAI 模型并允许模型联网搜索，生成具体改装方案和零件清单。

联网搜索使用 OpenAI Responses API 的 `web_search` 工具。

## 重要安全提醒

你刚才把 OpenAI API key 发在了聊天里。建议立刻到 OpenAI 控制台撤销这个 key，并新建一个 key。不要把真实 key 写入代码、README、截图或公开仓库。

## 安装

```powershell
cd C:\Users\Administrator\Documents\Codex\2026-06-24\wo-x\outputs\car_mod_agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

如果 `python --version` 没有正常输出版本号，而是打开 Microsoft Store 或直接失败，请先安装 Python 3.10+，或在 Codex 桌面环境里使用 bundled Python：

```powershell
& "C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m venv .venv
```

## 配置 API key

PowerShell 当前窗口临时配置：

```powershell
$env:OPENAI_API_KEY = "sk-your-new-api-key"
```

如果这个 key 是在目标 Project 里创建的，程序会自动归属到该 Project。若你使用的是用户级/旧 key，或想显式指定 Project，可以设置：

Git Bash：

```bash
export OPENAI_PROJECT="proj_your_project_id"
```

PowerShell：

```powershell
$env:OPENAI_PROJECT = "proj_your_project_id"
```

也可以运行时传入：

```bash
./run_real.sh --project "proj_your_project_id" --car "2020 BMW 330i G20" --goal "daily street" --budget "12000 USD"
```

可选：指定模型。默认是 `gpt-5.5`。

```powershell
$env:OPENAI_MODEL = "gpt-5.5"
```

## 运行

Web UI：

```bash
bash ./run_ui.sh
```

然后打开：

```text
http://127.0.0.1:8765
```

交互式运行：

```powershell
python .\car_mod_agent.py
```

更安全的真实 API 运行方式：使用脚本隐藏输入 key，key 只进入当前进程环境变量，不写入文件。

Git Bash：

```bash
./run_real.sh --car "2020 BMW 330i G20, B48, RWD" --goal "daily street + occasional track day" --budget "12000 USD"
```

正常联网版入口：

```bash
./run_online.sh \
  --car "2020 BMW 330i G20, B48, RWD" \
  --goal "daily street + occasional track day" \
  --budget "12000 USD" \
  --output real_plan.md
```

`run_online.sh` 默认开启 `web_search`，使用 `medium` 搜索上下文、`3000` 输出 token 上限、`180` 秒超时，适合作为日常正式运行版本。

更快的联网版：

```bash
./run_real.sh \
  --fast \
  --timeout 90 \
  --car "2020 BMW 330i G20, B48, RWD" \
  --goal "daily street + occasional track day" \
  --budget "12000 USD"
```

深度报告版会更慢，但会给模型更多网页上下文和更长输出：

```bash
./run_real.sh \
  --search-context-size medium \
  --max-output-tokens 3500 \
  --timeout 240 \
  --car "2020 BMW 330i G20, B48, RWD" \
  --goal "daily street + occasional track day" \
  --budget "12000 USD"
```

如果输入 API key 后看起来一直不动，先用不联网搜索的诊断命令确认 key、Project、模型和网络是否可用：

```bash
./run_real.sh \
  --no-web-search \
  --timeout 45 \
  --car "2020 BMW 330i G20, B48, RWD" \
  --goal "daily street" \
  --budget "12000 USD"
```

诊断通过后，再去掉 `--no-web-search` 运行真实联网搜索版。联网搜索会更慢，建议把 `--timeout` 设为 `180` 或更高。

PowerShell：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_real.ps1 --car "2020 BMW 330i G20, B48, RWD" --goal "daily street + occasional track day" --budget "12000 USD"
```

一次性传参运行：

```powershell
python .\car_mod_agent.py `
  --car "2020 BMW 330i G20, B48, RWD" `
  --goal "daily street + occasional track day" `
  --budget "12000 USD" `
  --region "United States" `
  --preferences "reliable, reversible, avoid loud exhaust"
```

保存结果：

```powershell
python .\car_mod_agent.py --output plan.md
```

## 输出内容

程序会输出：

- 用户需求摘要
- 分阶段改装方案
- 具体零件清单、价格区间、优先级和购买/搜索关键词
- 兼容性检查点
- 法规、保险、保修、排放和安全风险
- 预算分配和取舍建议

## 说明

车辆改装会影响安全、合法性、保险、保修和排放合规。这个工具用于方案研究，实际购买和安装前请让有资质的技师确认兼容性和当地法规。
