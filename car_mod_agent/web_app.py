from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from car_mod_agent import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_REASONING_EFFORT,
    DEFAULT_SEARCH_CONTEXT_SIZE,
    DEFAULT_TIMEOUT_SECONDS,
    UserRequest,
    create_demo_report,
    create_report,
)


HTML_PAGE = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AI Car Modification Agent</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f8;
      --panel: #ffffff;
      --line: #d8dde3;
      --line-strong: #b9c1ca;
      --text: #16202a;
      --muted: #64717f;
      --accent: #087f8c;
      --accent-strong: #06616b;
      --danger: #b42318;
      --ok: #16794c;
      --shadow: 0 10px 28px rgba(20, 31, 43, 0.08);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--text);
    }

    .app {
      min-height: 100vh;
      display: grid;
      grid-template-rows: auto 1fr;
    }

    header {
      height: 58px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 22px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
      font-weight: 700;
    }

    .mark {
      width: 30px;
      height: 30px;
      border-radius: 7px;
      display: grid;
      place-items: center;
      background: #dff3f1;
      color: var(--accent-strong);
      border: 1px solid #b9dedb;
      flex: 0 0 auto;
    }

    .status {
      min-width: 160px;
      text-align: right;
      color: var(--muted);
      font-size: 13px;
      white-space: nowrap;
    }

    main {
      display: grid;
      grid-template-columns: minmax(340px, 430px) minmax(0, 1fr);
      gap: 16px;
      padding: 16px;
      min-height: 0;
    }

    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      min-height: 0;
    }

    .form-panel {
      overflow: auto;
      padding: 16px;
    }

    .output-panel {
      display: grid;
      grid-template-rows: auto 1fr;
      overflow: hidden;
    }

    .output-toolbar {
      height: 48px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 0 14px;
      border-bottom: 1px solid var(--line);
    }

    .toolbar-actions {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    form {
      display: grid;
      gap: 14px;
    }

    .grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }

    label {
      display: grid;
      gap: 6px;
      color: var(--muted);
      font-size: 12px;
      font-weight: 650;
    }

    input, textarea, select {
      width: 100%;
      border: 1px solid var(--line-strong);
      border-radius: 7px;
      padding: 9px 10px;
      background: #fff;
      color: var(--text);
      font: inherit;
      font-size: 14px;
      outline: none;
    }

    textarea {
      min-height: 76px;
      resize: vertical;
      line-height: 1.45;
    }

    input:focus, textarea:focus, select:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(8, 127, 140, 0.14);
    }

    .check-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 0;
      color: var(--muted);
      font-size: 13px;
      border-top: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
    }

    .check-row input {
      width: 18px;
      height: 18px;
      accent-color: var(--accent);
    }

    button {
      border: 1px solid var(--line-strong);
      border-radius: 7px;
      background: #fff;
      color: var(--text);
      font: inherit;
      font-size: 14px;
      font-weight: 700;
      height: 38px;
      padding: 0 13px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      white-space: nowrap;
    }

    button.primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      width: 100%;
    }

    button:hover:not(:disabled) { border-color: var(--accent); }
    button.primary:hover:not(:disabled) { background: var(--accent-strong); }
    button:disabled { opacity: 0.58; cursor: not-allowed; }

    .output {
      margin: 0;
      padding: 16px;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: "Cascadia Mono", "SFMono-Regular", Consolas, monospace;
      font-size: 13px;
      line-height: 1.55;
      background: #fbfcfd;
    }

    .placeholder {
      color: var(--muted);
    }

    .error { color: var(--danger); }
    .success { color: var(--ok); }

    @media (max-width: 880px) {
      header { padding: 0 14px; }
      main {
        grid-template-columns: 1fr;
        grid-template-rows: auto minmax(420px, 1fr);
      }
      .grid-2 { grid-template-columns: 1fr; }
      .status { min-width: 90px; }
    }
  </style>
</head>
<body>
  <div class="app">
    <header>
      <div class="brand">
        <div class="mark" aria-hidden="true">AI</div>
        <div>Car Modification Agent</div>
      </div>
      <div id="status" class="status">Ready</div>
    </header>

    <main>
      <section class="panel form-panel">
        <form id="agent-form">
          <label>
            OpenAI API Key
            <input id="api_key" name="api_key" type="password" autocomplete="off" />
          </label>

          <div class="grid-2">
            <label>
              Model
              <input name="model" value="{{DEFAULT_MODEL}}" />
            </label>
            <label>
              Project ID
              <input name="project" placeholder="proj_..." />
            </label>
          </div>

          <label>
            车辆信息
            <input name="car" required value="2020 BMW 330i G20, B48, RWD" />
          </label>

          <label>
            改装用途
            <textarea name="goal" required>日常街道 + 偶尔赛道日，想提升操控和刹车，动力小幅提升即可</textarea>
          </label>

          <div class="grid-2">
            <label>
              预算
              <input name="budget" required value="12000 USD" />
            </label>
            <label>
              地区
              <input name="region" value="United States" />
            </label>
          </div>

          <label>
            偏好和限制
            <textarea name="preferences">可靠、低调、不要太吵、尽量可恢复原厂</textarea>
          </label>

          <label>
            已有改装/维护状态
            <input name="existing_mods" value="stock or unknown" />
          </label>

          <label>
            安装方式/机械能力
            <input name="mechanical_skill" value="professional shop preferred" />
          </label>

          <div class="grid-2">
            <label>
              搜索上下文
              <select name="search_context_size">
                <option value="low">low</option>
                <option value="medium" selected>medium</option>
                <option value="high">high</option>
              </select>
            </label>
            <label>
              Timeout
              <input name="timeout" type="number" min="15" step="5" value="180" />
            </label>
          </div>

          <div class="grid-2">
            <label>
              输出 Tokens
              <input name="max_output_tokens" type="number" min="800" step="100" value="3000" />
            </label>
            <label>
              Reasoning
              <select name="reasoning_effort">
                <option value="none" selected>none</option>
                <option value="low">low</option>
                <option value="medium">medium</option>
                <option value="high">high</option>
                <option value="xhigh">xhigh</option>
                <option value="auto">auto</option>
              </select>
            </label>
          </div>

          <div class="check-row">
            <span>Web Search</span>
            <input name="use_web_search" type="checkbox" checked />
          </div>

          <button id="submit" class="primary" type="submit">生成方案</button>
        </form>
      </section>

      <section class="panel output-panel">
        <div class="output-toolbar">
          <strong>报告</strong>
          <div class="toolbar-actions">
            <button id="copy" type="button">复制</button>
            <button id="clear" type="button">清空</button>
          </div>
        </div>
        <pre id="output" class="output placeholder">等待输入。</pre>
      </section>
    </main>
  </div>

  <script>
    const form = document.querySelector("#agent-form");
    const output = document.querySelector("#output");
    const statusNode = document.querySelector("#status");
    const submit = document.querySelector("#submit");
    const copyButton = document.querySelector("#copy");
    const clearButton = document.querySelector("#clear");
    let timer = null;

    function setOutput(text, className = "") {
      output.textContent = text;
      output.className = "output " + className;
    }

    function formPayload() {
      const data = new FormData(form);
      return {
        api_key: data.get("api_key").trim(),
        model: data.get("model").trim(),
        project: data.get("project").trim(),
        car: data.get("car").trim(),
        goal: data.get("goal").trim(),
        budget: data.get("budget").trim(),
        region: data.get("region").trim(),
        preferences: data.get("preferences").trim(),
        existing_mods: data.get("existing_mods").trim(),
        mechanical_skill: data.get("mechanical_skill").trim(),
        search_context_size: data.get("search_context_size"),
        timeout: Number(data.get("timeout")),
        max_output_tokens: Number(data.get("max_output_tokens")),
        reasoning_effort: data.get("reasoning_effort"),
        use_web_search: Boolean(data.get("use_web_search"))
      };
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const payload = formPayload();
      if (!payload.car || !payload.goal || !payload.budget) return;

      submit.disabled = true;
      const started = Date.now();
      setOutput("正在生成...", "placeholder");
      statusNode.textContent = "0s";
      timer = setInterval(() => {
        statusNode.textContent = Math.round((Date.now() - started) / 1000) + "s";
      }, 1000);

      try {
        const response = await fetch("/api/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.error || "Request failed");
        }
        setOutput(data.report, "success");
        statusNode.textContent = data.elapsed_seconds.toFixed(1) + "s";
      } catch (error) {
        setOutput(String(error.message || error), "error");
        statusNode.textContent = "Error";
      } finally {
        clearInterval(timer);
        submit.disabled = false;
      }
    });

    copyButton.addEventListener("click", async () => {
      await navigator.clipboard.writeText(output.textContent);
      statusNode.textContent = "Copied";
    });

    clearButton.addEventListener("click", () => {
      setOutput("等待输入。", "placeholder");
      statusNode.textContent = "Ready";
    });
  </script>
</body>
</html>
"""


class AgentHTTPServer(ThreadingHTTPServer):
    def __init__(self, server_address: tuple[str, int], handler_class: type[BaseHTTPRequestHandler], dev_errors: bool):
        super().__init__(server_address, handler_class)
        self.dev_errors = dev_errors


class Handler(BaseHTTPRequestHandler):
    server: AgentHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            html = HTML_PAGE.replace("{{DEFAULT_MODEL}}", DEFAULT_MODEL)
            self.send_text(html, "text/html; charset=utf-8")
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        if self.path != "/api/generate":
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return

        try:
            payload = self.read_json()
            started = time.monotonic()
            report = self.generate(payload)
            elapsed = time.monotonic() - started
            self.send_json({"report": report, "elapsed_seconds": elapsed})
        except ValueError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            detail = str(exc)
            if self.server.dev_errors:
                detail = f"{detail}\n\n{traceback.format_exc()}"
            self.send_json({"error": detail}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            raise ValueError("Missing request body")
        if length > 1_000_000:
            raise ValueError("Request body is too large")
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object")
        return data

    def generate(self, payload: dict[str, Any]) -> str:
        request = UserRequest(
            car=required_text(payload, "car"),
            goal=required_text(payload, "goal"),
            budget=required_text(payload, "budget"),
            region=text_value(payload, "region", "United States"),
            preferences=text_value(payload, "preferences", "reliable, safe, street-friendly"),
            existing_mods=text_value(payload, "existing_mods", "stock or unknown"),
            mechanical_skill=text_value(payload, "mechanical_skill", "professional shop preferred"),
        )

        if bool(payload.get("demo")):
            return create_demo_report(request)

        api_key = text_value(payload, "api_key", "") or os.getenv("OPENAI_API_KEY", "")
        if not api_key:
            raise ValueError("Missing OpenAI API key")

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("openai package is not installed. Run pip install -r requirements.txt") from exc

        model = text_value(payload, "model", DEFAULT_MODEL)
        project = text_value(payload, "project", "") or os.getenv("OPENAI_PROJECT")
        timeout = float(payload.get("timeout") or DEFAULT_TIMEOUT_SECONDS)
        client = OpenAI(api_key=api_key, project=project, timeout=timeout)

        return create_report(
            client,
            request,
            model,
            use_web_search=bool(payload.get("use_web_search", True)),
            search_context_size=choice_value(payload, "search_context_size", {"low", "medium", "high"}, "medium"),
            max_output_tokens=int(payload.get("max_output_tokens") or 3000),
            reasoning_effort=choice_value(
                payload,
                "reasoning_effort",
                {"auto", "none", "minimal", "low", "medium", "high", "xhigh"},
                DEFAULT_REASONING_EFFORT,
            ),
            fast=False,
        )

    def send_text(self, body: str, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def send_json(self, data: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)


def text_value(payload: dict[str, Any], key: str, default: str) -> str:
    value = payload.get(key)
    if value is None:
        return default
    return str(value).strip() or default


def required_text(payload: dict[str, Any], key: str) -> str:
    value = text_value(payload, key, "")
    if not value:
        raise ValueError(f"Missing required field: {key}")
    return value


def choice_value(payload: dict[str, Any], key: str, choices: set[str], default: str) -> str:
    value = text_value(payload, key, default)
    if value not in choices:
        raise ValueError(f"Invalid {key}: {value}")
    return value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the car modification agent web UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--dev-errors", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    server = AgentHTTPServer((args.host, args.port), Handler, dev_errors=args.dev_errors)
    url = f"http://{args.host}:{args.port}"
    print(f"UI server running at {url}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nUI server stopped", flush=True)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
