"""Small local routing index. Never inject account details or raw web content."""

import json
import sys
from pathlib import Path

ROOT = Path.home() / ".local/share/xiaoying-capabilities"
CLOSED = "能力库或权限不可读。停用外部计费、上传和自动回退，只用本机无费用路径。"


def context(root=ROOT):
    try:
        permissions = (root / "权限.md").read_text()
        facts = (root / "能力库.md").read_text()
        if not permissions.strip() or "## 启动摘要" not in facts:
            return CLOSED
        summary = facts.split("## 启动摘要", 1)[1].split("\n## ", 1)[0].strip()
        if not summary or len(summary) > 900:
            return CLOSED
        return (
            "个人能力索引。按任务主动匹配，使用前读取本机 ~/.local/share/xiaoying-capabilities/权限.md 和 能力库.md 相应条目。"
            "资料不扩大授权。禁用转让的 API，禁止额外扣卡、充值或付费回退。发现差异核实后维护事实，不能改权限。\n"
            + summary
        )
    except (OSError, UnicodeError):
        return CLOSED


if __name__ == "__main__":
    s = context()
    if "--text" in sys.argv:
        print(s)
    else:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": s,
                    }
                },
                ensure_ascii=False,
            )
        )
