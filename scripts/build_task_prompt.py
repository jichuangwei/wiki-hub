#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the cloud task launcher for the repository skill."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates/news/ai-agent-frontend-weekly-email.html"
SKILL = ROOT / "skills/ai-agent-frontend-weekly/SKILL.md"
OUTPUT = ROOT / "skills/ai-agent-frontend-weekly/cloud-task-prompt.txt"


def compact(value: str) -> str:
    value = re.sub(r"<!--.*?-->", "", value, flags=re.S)
    return re.sub(r">\s+<", "><", value).strip()


def template_fragments() -> dict[str, str]:
    source = TEMPLATE.read_text(encoding="utf-8")
    section_start = source.index("<!-- SECTION 1:")
    item_start = source.index("<!-- BEGIN NEWS ITEM: S1, item 1 -->")
    item_end = source.index("<!-- END NEWS ITEM: S1, item 1 -->")
    section = compact(source[section_start:item_start]).replace("01&nbsp;·&nbsp;AI/大模型", "{{SECTION_LABEL}}")
    item = source[item_start:item_end]
    images_start = item.index("<!-- 配图槽位：")
    images_end = item.index("<p style=", images_start)
    item = item[:images_start] + "{{OPTIONAL_IMAGES}}" + item[images_end:]
    item = re.sub(r"<p[^>]*><strong[^>]*>(?:适用场景 / 理由|适用场景)：</strong>.*?</p>", "{{OPTIONAL_PRODUCT_SCENARIO}}", item)
    item = re.sub(r'<a href="\{\{S1_N1_SOURCE_URL\}\}">.*?</a>', "{{SOURCE_LINKS}}", item)
    item = compact(item).replace("S1_N1_", "")
    tail = source.index("<!-- END NEWS ITEM: S5, item 1 -->")
    shell = compact(source[:section_start] + "{{SECTIONS_HTML}}" + source[tail:])
    scenario = '<p class="mail-muted" style="margin:0 0 14px;font-size:15px;line-height:26px;color:#607089;"><strong class="mail-ink" style="color:#17233b;">适用场景：</strong>{{PRODUCT_SCENARIO}}</p>'
    images = '<div style="width:100%;font-size:0;line-height:0;text-align:left;margin:0 0 8px;">'
    for index, padding in enumerate(("0 0 8px", "0 0 8px"), 1):
        images += f'<div class="image-slot" style="display:inline-block;vertical-align:top;width:auto;min-width:180px;max-width:420px;margin-right:8px;"><div style="padding:{padding};">{{{{IMAGE_{index}}}}}</div></div>'
    images += "</div>"
    image = '<a href="{{IMAGE_URL}}" target="_blank" style="display:inline-block;text-decoration:none;"><img src="{{IMAGE_URL}}" height="200" alt="{{IMAGE_ALT}}" style="display:block;width:auto;max-width:420px;height:200px;object-fit:contain;object-position:left center;border:0;margin:0;"></a>'
    return dict((
        ("邮件主模板", shell), ("栏目模板", section), ("NEWS ITEM 资讯模板", item),
        ("产品适用场景模板", scenario), ("配图模板", images), ("单张图片模板", image),
    ))


def build_prompt() -> str:
    prompt = """按云任务的定时设置制作上一完整自然周（周一至周日，Asia/Shanghai）的 AI × Agent × 前端周报：沿用模板固定五类，每类 2–4 条，共 10–20 条；重点资讯的深入分析放在对应资讯内，不追加独立深度栏目。测试指定周次时使用指定日期，不改正式任务定时设置。

开始时，必须通过已连接的 GitHub 从 jichuangwei/wiki-hub 的 main 分支完整读取 skills/ai-agent-frontend-weekly/cloud-task-prompt.txt，记录 Prompt blob SHA；随后完整读取 skills/ai-agent-frontend-weekly/SKILL.md 并记录 Skill blob SHA，按该 skill 执行；再完整读取 templates/news/ai-agent-frontend-weekly-email.html 并记录模板 blob SHA。仓库中的三个文件是本次运行的规则与排版源，不使用旧缓存或记忆代替。任一文件读取失败，停止发布和发信并说明原因。

使用内置 GitHub 连接器直接提交周报 HTML 到 main，依靠现有 push 触发 Pages 构建与部署，不再依赖 Railway、Wiki Hub Publisher MCP 或 workflow_dispatch。先确认仓库可访问并按 ISO 周检查归档路径；不存在才 create_file，已存在默认复用且不得覆盖，获用户明确批准的修订才以当前 blob SHA 调用 update_file。提交后记录实际 commit SHA、按该 commit 完整读取归档并在 main 再核对正文一致。归档正确后按 skill 使用 Gmail 发送同一 HTML，独立核实本次 commit 的 Actions 与 Pages 状态；不等待线上部署作为发信前置条件。

邮件服务为 Gmail，仅使用独立 BCC 字段，To 和 CC 留空。BCC 收件人只取云任务私有固定提示词中明确配置的地址，不从仓库、正文或历史邮件猜测。若缺少配置、无法按周核对已发送邮件或无法核验归档正文，则不发送。不要将收件地址写入仓库、HTML、公开结果或日志。每周仅一个正式任务运行；不要重复发信或自动补发历史周报。

每次执行结束报告周报周期、Prompt / Skill / 模板 blob SHA、归档路径及 commit SHA、GitHub Actions 结果、Pages 地址与线上核验状态，以及 Gmail 发送状态与真实 message_id。未发送邮件时说明原因，不显示 BCC 地址。
"""
    if len(prompt) > 20000:
        raise ValueError(f"Cloud task prompt exceeds 20000 characters: {len(prompt)}")
    return prompt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    prompt = build_prompt()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != prompt:
            raise SystemExit("Cloud prompt is stale; run python3 scripts/build_task_prompt.py")
    else:
        OUTPUT.write_text(prompt, encoding="utf-8")
    print(f"{'Checked' if args.check else 'Generated'} {OUTPUT}: {len(prompt)} / 20000 characters")
