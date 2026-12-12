"""Extract editable task parameters using the selected cloud API."""
import json
import re

from .guides import EXPECTED, META, VENUES
from .model import CLOUD_MODELS, ask

RULE_IDS = tuple(META)


def parse_intent(instruction, provider="deepseek", key=""):
    if provider not in CLOUD_MODELS:
        raise ValueError("请选择云端模型")
    venue_field = {"type": "string", "enum": ["", *VENUES]}
    strings = {"type": "array", "items": {"type": "string"}, "maxItems": 5}
    fields = {
        "mode": {"type": "string", "enum": ["audit", "repair", "migrate", ""]},
        "source": venue_field, "target": venue_field, "constraints": strings,
        "priority": {"type": "array", "items": {"type": "string", "enum": list(RULE_IDS)}, "maxItems": 8},
        "deliverables": strings, "confirm": strings,
    }
    prompt = (
        "从用户原话提取投稿任务，返回 JSON。audit 只检查，repair 修复，migrate 转投。"
        "source 是明确提到的原刊，target 是目标刊。没有提到的字段用空字符串或空数组，严禁猜原刊。"
        "目标选项：" + json.dumps({k: v[0] for k, v in VENUES.items()}, ensure_ascii=False) +
        "。constraints 逐字摘出用户的限制，例如保留研究正文。priority 仅列用户特别提出的检查，ANON=匿名，"
        "CHECKLIST=检查清单，LETTER=投稿信，FIGURES=图片，STYLE=模板，BUILD=编译。"
        "deliverables 列所求交付物。confirm 只从用户原话摘录需作者决定的短语，禁止自行补充事项。"
        "任务在副本中执行，不能代写研究正文、声明或自动投稿。超出能力的请求列入 confirm。"
        "\n用户原话：" + instruction
    )
    result, info = ask(provider, prompt, {"type": "object", "properties": fields, "required": list(fields)}, key)
    if (result["mode"] not in fields["mode"]["enum"]
            or any(result[k] not in venue_field["enum"] for k in ("source", "target"))):
        raise ValueError("无法识别投稿参数")
    for key in ("constraints", "priority", "deliverables", "confirm"):
        if not isinstance(result[key], list) or any(not isinstance(v, str) for v in result[key]):
            raise ValueError("无法识别任务字段")
        result[key] = list(dict.fromkeys(v.strip()[:160] for v in result[key] if v.strip()))[:8]
    result["priority"] = [v for v in result["priority"] if v in RULE_IDS]
    result["confirm"] = [value for value in result["confirm"] if value in instruction]
    # Keep an explicit preservation request visible even if the model omits it.
    for phrase in re.findall(r"(?:保留|保持|不改动|不修改)(?:原有|原始|研究|论文)?正文", instruction):
        if not any(phrase in value for value in result["constraints"]):
            result["constraints"].append(phrase)
    if result["target"]:
        available = set(EXPECTED[result["target"]]) | {"BUILD", "FIGURES", "CITATIONS"}
        for rule in result["priority"]:
            if rule not in available:
                result["confirm"].append(META[rule][0] + "未列入该目标的已支持条款，请自行复核")
    for key, note in (("mode", "请选择任务类型"), ("target", "请选择目标期刊或会议"), ("source", "请选择原期刊或会议")):
        if not result[key] and (key != "source" or result["mode"] == "migrate"):
            if note not in result["confirm"]:
                result["confirm"].append(note)
    tools = [{"rule": rule, "label": META[rule][0], "function": META[rule][1]}
             for rule in result["priority"]]
    return {**{k: result[k] for k in fields}, "tools": tools, "model": info["model"], "provider": provider}
