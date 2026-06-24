from __future__ import annotations

import argparse
import os
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path


DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.5")
DEFAULT_TIMEOUT_SECONDS = float(os.getenv("OPENAI_TIMEOUT", "120"))
DEFAULT_SEARCH_CONTEXT_SIZE = os.getenv("OPENAI_SEARCH_CONTEXT_SIZE", "low")
DEFAULT_MAX_OUTPUT_TOKENS = int(os.getenv("OPENAI_MAX_OUTPUT_TOKENS", "2200"))
DEFAULT_REASONING_EFFORT = os.getenv("OPENAI_REASONING_EFFORT", "none")


SYSTEM_PROMPT = """
You are a senior automotive modification planner and parts researcher.

Your job is to recommend a practical, specific, budget-aware vehicle
modification plan. Use web search when needed to verify current availability,
typical pricing, compatibility notes, and regional legal constraints.

Rules:
- Ask the model-side research process to prefer current manufacturer,
  retailer, forum, motorsport, and installation references where useful.
- Prioritize reliability, safety, legal compliance, and fitment over peak
  performance numbers.
- Never recommend deleting emissions equipment or disabling road-safety
  systems for street use.
- Distinguish street-legal advice from track/off-road-only ideas.
- Include conservative price ranges because parts pricing changes.
- State assumptions clearly when the user's vehicle details are incomplete.
- For high-risk upgrades such as forced induction, brake hydraulics, fuel
  systems, suspension geometry, wheels/tires, ECU tuning, cages, seats, and
  harnesses, require professional verification before purchase or install.
- Output in Chinese unless the user explicitly asks for another language.
""".strip()


REPORT_TEMPLATE = """
请基于下面的用户需求，联网搜索并输出一个具体、可执行、预算敏感的车辆改装方案。

当前日期: {today}
车辆信息: {car}
改装目标/用途: {goal}
预算: {budget}
地区/法规环境: {region}
偏好和限制: {preferences}
已有改装/维护状态: {existing_mods}
机械能力/是否自己安装: {mechanical_skill}

请输出 Markdown，结构必须包含：

1. 需求判断
   - 这台车和这个用途的主要矛盾是什么
   - 预算是否足够，哪里需要取舍

2. 推荐总方案
   - 按阶段列出 Stage 0 / Stage 1 / Stage 2
   - 每个阶段说明目标、预估花费、为什么先做它

3. 具体改装件清单
   表格列：
   - 优先级
   - 系统类别
   - 零件/服务
   - 推荐品牌或搜索关键词
   - 预估价格区间
   - 兼容性检查点
   - 安装难度
   - 是否适合街道
   - 备注

4. 不建议购买清单
   - 说明哪些热门改装暂时不适合，以及原因

5. 预算分配
   - 用金额或百分比说明轮胎、刹车、悬挂、动力、维护、安装、预留金怎么分

6. 购买前检查清单
   - 年款/底盘/发动机/驱动形式/轮毂规格/刹车规格/法规/保修/保险

7. 风险和法律提示
   - 排放、噪音、灯光、轮胎外凸、保险、年检、赛道安全

8. 后续问题
   - 列出最多 8 个问题，用户回答后可以进一步精确方案

引用或来源：
- 在关键价格、兼容性或法规判断旁尽量附上网页来源名称或链接。
- 如果搜不到可靠来源，请明确说“未找到可靠来源”，不要编造。
""".strip()


@dataclass
class UserRequest:
    car: str
    goal: str
    budget: str
    region: str
    preferences: str
    existing_mods: str
    mechanical_skill: str


def ask(prompt: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or (default or "")


def collect_interactive() -> UserRequest:
    print("AI 改装方案 Agent")
    print("请尽量写清楚年款、车型、发动机、驱动形式和地区。")
    print()
    return UserRequest(
        car=ask("车辆信息，例如 2020 BMW 330i G20 B48 RWD"),
        goal=ask("改装目标/用途，例如 日常街道、赛道日、越野、姿态、漂移"),
        budget=ask("预算，例如 30000 RMB / 12000 USD"),
        region=ask("所在地区/法规环境", "United States"),
        preferences=ask("偏好和限制，例如 可靠、低调、可恢复原厂、不想太吵", "reliable, safe, street-friendly"),
        existing_mods=ask("已有改装/维护状态", "stock or unknown"),
        mechanical_skill=ask("安装方式/机械能力", "professional shop preferred"),
    )


def build_user_request(args: argparse.Namespace) -> UserRequest:
    if not any(
        [
            args.car,
            args.goal,
            args.budget,
            args.region,
            args.preferences,
            args.existing_mods,
            args.mechanical_skill,
        ]
    ):
        return collect_interactive()

    missing = [name for name in ["car", "goal", "budget"] if not getattr(args, name)]
    if missing:
        print(f"缺少必要参数: {', '.join(missing)}", file=sys.stderr)
        print("可以不带参数进入交互模式，或至少提供 --car --goal --budget。", file=sys.stderr)
        raise SystemExit(2)

    return UserRequest(
        car=args.car,
        goal=args.goal,
        budget=args.budget,
        region=args.region or "United States",
        preferences=args.preferences or "reliable, safe, street-friendly",
        existing_mods=args.existing_mods or "stock or unknown",
        mechanical_skill=args.mechanical_skill or "professional shop preferred",
    )


def create_report(
    client: object,
    request: UserRequest,
    model: str,
    use_web_search: bool,
    search_context_size: str,
    max_output_tokens: int,
    reasoning_effort: str,
    fast: bool,
) -> str:
    user_prompt = REPORT_TEMPLATE.format(
        today=date.today().isoformat(),
        car=request.car,
        goal=request.goal,
        budget=request.budget,
        region=request.region,
        preferences=request.preferences,
        existing_mods=request.existing_mods,
        mechanical_skill=request.mechanical_skill,
    )
    if fast:
        user_prompt += (
            "\n\nFAST MODE: Keep the answer concise. Prefer a practical top-8 parts list, "
            "short risk notes, and only the most important sources. Avoid long explanations."
        )

    kwargs: dict[str, object] = {
        "model": model,
        "instructions": SYSTEM_PROMPT,
        "input": user_prompt,
        "max_output_tokens": max_output_tokens,
    }
    if reasoning_effort != "auto":
        kwargs["reasoning"] = {"effort": reasoning_effort}
    if use_web_search:
        kwargs["tools"] = [{"type": "web_search", "search_context_size": search_context_size}]

    print(
        (
            f"正在调用 OpenAI 模型 {model}，联网搜索: {'开启' if use_web_search else '关闭'}，"
            f"搜索上下文: {search_context_size if use_web_search else 'n/a'}，"
            f"输出上限: {max_output_tokens} tokens ..."
        ),
        file=sys.stderr,
        flush=True,
    )
    print("首次真实请求可能需要几十秒；如果网络或搜索较慢，最多等待当前 timeout。", file=sys.stderr, flush=True)
    started_at = time.monotonic()
    response = client.responses.create(**kwargs)
    elapsed = time.monotonic() - started_at
    print(f"OpenAI 已返回结果，用时 {elapsed:.1f} 秒，正在整理输出 ...", file=sys.stderr, flush=True)

    if getattr(response, "output_text", None):
        return response.output_text

    chunks: list[str] = []
    for item in getattr(response, "output", []) or []:
        for content in getattr(item, "content", []) or []:
            text = getattr(content, "text", None)
            if text:
                chunks.append(text)
    return "\n".join(chunks).strip()


def create_demo_report(request: UserRequest) -> str:
    return f"""
# AI 改装方案 Demo

> Demo 模式没有调用 OpenAI，也没有联网搜索；下面是用于演示产品流程的示例输出。真实运行时会根据网页搜索结果更新品牌、价格和兼容性判断。

## 1. 需求判断

车辆信息：{request.car}

改装目标：{request.goal}

预算：{request.budget}

地区：{request.region}

这类需求通常先解决“安全、抓地、热衰减和可靠性”，再考虑动力。预算有限时，轮胎、刹车维护、基础悬挂和油液优先级高于进排气、外观件或激进 ECU 程序。

## 2. 推荐总方案

### Stage 0：基线维护与检查

预估花费：预算的 15%-25%

先确认车辆健康状态：机油、变速箱油、刹车油、冷却系统、火花塞、轮毂/轮胎规格、底盘胶套、四轮定位。没有健康基线，后续改装很容易把问题放大。

### Stage 1：轮胎 + 刹车 + 定位

预估花费：预算的 35%-50%

这是日常和偶尔激烈驾驶最明显、也最可靠的升级路线。优先选择高性能街胎、耐高温刹车片、高沸点刹车油，并做适合用途的四轮定位。

### Stage 2：轻量悬挂和冷却

预估花费：预算的 25%-40%

如果还有预算，再考虑高质量避震、防倾杆、进气温度/机油温度管理。动力升级放在最后，且需要确认当地排放法规和保修影响。

## 3. 具体改装件清单

| 优先级 | 系统类别 | 零件/服务 | 推荐品牌或搜索关键词 | 预估价格区间 | 兼容性检查点 | 安装难度 | 是否适合街道 | 备注 |
|---|---|---|---|---|---|---|---|---|
| P0 | 维护 | 全车健康检查 + 油液 | OEM fluid, Motul, Liqui Moly, Castrol | 预算 10%-15% | 年款、发动机、变速箱型号 | 中 | 是 | 先排除漏油、异响、故障码 |
| P0 | 刹车 | 高沸点刹车油 | Motul RBF 600, Castrol SRF search | 20-80 USD/L | DOT 规格、换油周期 | 中 | 是 | 赛道日前必须关注热衰减 |
| P1 | 轮胎 | 高性能街胎 | Michelin PS4S, Continental ECS02, Bridgestone Potenza Sport | 600-1400 USD/set | 轮毂尺寸、载重、速度级别 | 低 | 是 | 最先产生体感提升 |
| P1 | 刹车 | 街道/轻赛道刹车片 | Ferodo DS2500, Hawk HPS 5.0, EBC Yellowstuff | 180-450 USD/axle | 卡钳型号、噪音粉尘接受度 | 中 | 是 | 不建议直接上纯赛道片 |
| P1 | 底盘 | 性能四轮定位 | performance alignment specs | 150-300 USD | 胎宽、车高、用途 | 低 | 是 | 比盲目换件更划算 |
| P2 | 悬挂 | 高质量避震或短簧套装 | Bilstein B12/B14/B16, KW V1/V3, Ohlins Road & Track | 900-3500 USD | 底盘代号、电子避震、车高法规 | 高 | 是 | 避免过低导致几何变差 |
| P2 | 冷却 | 机油/变速箱冷却强化 | oil cooler kit vehicle model | 500-1500 USD | 空间、油管走位、保修 | 高 | 是 | 激烈驾驶比动力更需要 |
| P3 | 动力 | 保守 ECU tune | CARB legal tune, stage 1 tune | 500-1200 USD | 燃油标号、排放、保修 | 中 | 视地区 | 必须确认当地法规 |

## 4. 不建议购买清单

- 便宜绞牙避震：容易牺牲舒适性、抓地和可靠性。
- 过大轮毂：增加簧下质量，可能变慢且更容易蹭。
- 高流量头段/拆三元：街道使用通常有排放和年检风险。
- 只追求马力的 Stage 2/Stage 3：如果刹车、轮胎和冷却没跟上，收益很差。

## 5. 预算分配

- 维护和检查：15%
- 轮胎：25%-30%
- 刹车片/刹车油：15%-20%
- 四轮定位：5%
- 悬挂：20%-30%
- 安装工时和预留金：10%-15%

## 6. 购买前检查清单

- 年款、底盘代号、发动机代号、驱动形式
- 原厂轮毂宽度、ET、PCD、中心孔
- 当前轮胎尺寸和刹车卡钳型号
- 是否有电子避震、主动转向、主动防倾杆
- 当地排放、噪音、灯光、轮胎外凸法规
- 保险、保修、贷款/租赁条款

## 7. 风险和法律提示

街道车不要删除三元催化、氧传感器、气囊、安全带或稳定系统。座椅、六点式安全带和防滚架需要按用途成套设计，半吊子组合反而更危险。所有涉及刹车、转向、悬挂和燃油系统的项目都建议专业技师复核。

## 8. 后续问题

1. 你的具体年款、车型、发动机和驱动形式是什么？
2. 预算是否包含安装工时？
3. 主要是街道、山路、赛道日、越野还是外观姿态？
4. 能接受多大噪音、粉尘和舒适性损失？
5. 是否需要通过年检或排放检测？
6. 当前车况、里程和已有改装是什么？
7. 是否想保留原厂保修？
8. 你更偏向可靠低调，还是愿意为性能牺牲舒适性？
""".strip()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a web-researched car modification plan with OpenAI."
    )
    parser.add_argument("--car", help="Vehicle details: year, make, model, trim, engine, drivetrain.")
    parser.add_argument("--goal", help="Modification goal and use case.")
    parser.add_argument("--budget", help="Total budget, including currency.")
    parser.add_argument("--region", help="Region for availability and legal constraints.")
    parser.add_argument("--preferences", help="Preferences and constraints.")
    parser.add_argument("--existing-mods", help="Existing modifications and maintenance status.")
    parser.add_argument("--mechanical-skill", help="DIY ability or shop-install preference.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"OpenAI model. Default: {DEFAULT_MODEL}")
    parser.add_argument("--project", default=os.getenv("OPENAI_PROJECT"), help="Optional OpenAI project ID, or set OPENAI_PROJECT.")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS, help=f"Request timeout in seconds. Default: {DEFAULT_TIMEOUT_SECONDS:g}")
    parser.add_argument("--no-web-search", action="store_true", help="Disable web search to test API key/model/network first.")
    parser.add_argument("--search-context-size", choices=["low", "medium", "high"], default=DEFAULT_SEARCH_CONTEXT_SIZE, help=f"Web search context size. Default: {DEFAULT_SEARCH_CONTEXT_SIZE}")
    parser.add_argument("--max-output-tokens", type=int, default=DEFAULT_MAX_OUTPUT_TOKENS, help=f"Maximum output tokens. Default: {DEFAULT_MAX_OUTPUT_TOKENS}")
    parser.add_argument("--reasoning-effort", choices=["auto", "none", "minimal", "low", "medium", "high", "xhigh"], default=DEFAULT_REASONING_EFFORT, help=f"Reasoning effort. Use auto to omit this parameter. Default: {DEFAULT_REASONING_EFFORT}")
    parser.add_argument("--fast", action="store_true", help="Faster online run: low search context, no reasoning effort, and shorter output.")
    parser.add_argument("--output", help="Optional Markdown file path to save the report.")
    parser.add_argument("--demo", action="store_true", help="Run without OpenAI or web search and print a sample report.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    request = build_user_request(args)

    if args.demo:
        report = create_demo_report(request)
        if args.output:
            output_path = Path(args.output).expanduser().resolve()
            output_path.write_text(report, encoding="utf-8")
            print(f"已保存: {output_path}")
        else:
            print(report)
        return 0

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("错误: 请先设置 OPENAI_API_KEY 环境变量。", file=sys.stderr)
        return 1

    try:
        from openai import OpenAI
    except ImportError:
        print("错误: 未安装 openai Python 包。请先运行: pip install -r requirements.txt", file=sys.stderr)
        return 1

    search_context_size = "low" if args.fast else args.search_context_size
    max_output_tokens = min(args.max_output_tokens, 1400) if args.fast else args.max_output_tokens
    reasoning_effort = "none" if args.fast else args.reasoning_effort

    client = OpenAI(api_key=api_key, project=args.project, timeout=args.timeout)
    try:
        report = create_report(
            client,
            request,
            args.model,
            use_web_search=not args.no_web_search,
            search_context_size=search_context_size,
            max_output_tokens=max_output_tokens,
            reasoning_effort=reasoning_effort,
            fast=args.fast,
        )
    except Exception as exc:
        print(f"OpenAI 请求失败: {exc}", file=sys.stderr)
        print(
            "排查建议: 先用 --no-web-search 测试 key 和模型；若仍失败，检查网络、Project 权限、模型名和账户额度。若模型不接受 reasoning 参数，可加 --reasoning-effort auto。",
            file=sys.stderr,
        )
        return 1

    if not report:
        print("模型没有返回可用内容，请稍后重试或换一个模型。", file=sys.stderr)
        return 1

    if args.output:
        output_path = Path(args.output).expanduser().resolve()
        output_path.write_text(report, encoding="utf-8")
        print(f"已保存: {output_path}")
    else:
        print(report)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
