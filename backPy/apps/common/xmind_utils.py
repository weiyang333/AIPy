import io
import json
import uuid
import zipfile
from typing import List, Dict, Any


def parse_md_titles(md: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    lines = (md or "").splitlines()
    for i, raw in enumerate(lines, start=1):
        if "\t" in raw:
            raise ValueError(f"第 {i} 行包含 Tab，仅允许空格缩进")
        line = raw.rstrip(" ")
        if not line.strip():
            continue
        leading = len(line) - len(line.lstrip(" "))
        if leading % 2 != 0:
            raise ValueError(f"第 {i} 行缩进不是 2 的倍数")
        body = line[leading:]
        if not body.startswith("- "):
            raise ValueError(f"第 {i} 行不是合法列表项（需以 '- ' 开头）")
        text = body[2:].strip()
        if not text:
            raise ValueError(f"第 {i} 行列表文本不能为空")
        out.append({"level": leading // 2 + 1, "text": text})
    return out


def md_to_tree(md: str) -> Dict[str, Any]:
    titles = parse_md_titles(md)
    if not titles:
        return {"title": "中心主题", "children": []}
    root = {"title": titles[0]["text"], "children": []}
    stack: List[Dict[str, Any]] = [{"level": 1, "node": root}]
    for t in titles[1:]:
        node = {"title": t["text"], "children": []}
        while stack and stack[-1]["level"] >= t["level"]:
            stack.pop()
        parent = stack[-1]["node"] if stack else root
        parent["children"].append(node)
        stack.append({"level": t["level"], "node": node})
    return root


def _topic(node: Dict[str, Any]) -> Dict[str, Any]:
    out = {"id": str(uuid.uuid4()), "title": node["title"]}
    children = node.get("children") or []
    if children:
        out["children"] = {"attached": [_topic(c) for c in children]}
    return out


def markdown_to_xmind_bytes(md: str) -> bytes:
    tree = md_to_tree(md)
    content = [
        {
            "id": str(uuid.uuid4()),
            "class": "sheet",
            "title": "Sheet 1",
            "rootTopic": _topic(tree),
        }
    ]
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("content.json", json.dumps(content, ensure_ascii=False))
        zf.writestr("manifest.json", "{\"file-entries\":{\"content.json\":{},\"metadata.json\":{}}}")
        zf.writestr("metadata.json", "{}")
    return bio.getvalue()
