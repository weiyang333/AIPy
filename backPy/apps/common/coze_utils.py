import json
import uuid
import requests
from typing import Dict, Any, Generator, List, Optional, Tuple


def auth_headers(api_key: str, header_name: str) -> Dict[str, str]:
    if not api_key:
        return {"Content-Type": "application/json; charset=UTF-8"}
    if header_name.lower() == "authorization":
        return {
            "Content-Type": "application/json; charset=UTF-8",
            "Authorization": f"Bearer {api_key}",
        }
    return {
        "Content-Type": "application/json; charset=UTF-8",
        header_name: api_key,
    }


def _coerce_text(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        out = []
        for x in v:
            if isinstance(x, dict) and isinstance(x.get("text"), str):
                out.append(x["text"])
            elif isinstance(x, str):
                out.append(x)
        return "".join(out)
    if isinstance(v, dict):
        if isinstance(v.get("text"), str):
            return v["text"]
        if "content" in v:
            return _coerce_text(v["content"])
    return ""


def extract_delta_text(node: Dict[str, Any]) -> str:
    data = node.get("data") if isinstance(node.get("data"), dict) else {}
    for src in (data, node):
        t = _coerce_text(src.get("content"))
        if t:
            return t
        if isinstance(src.get("result"), str):
            return src["result"]
    msg = data.get("message") if isinstance(data.get("message"), dict) else {}
    t = _coerce_text(msg.get("content"))
    return t or ""


def extract_conversation_id(node: Dict[str, Any]) -> Optional[str]:
    if isinstance(node.get("conversation_id"), str):
        return node["conversation_id"]
    data = node.get("data")
    if isinstance(data, dict) and isinstance(data.get("conversation_id"), str):
        return data["conversation_id"]
    msg = node.get("message")
    if isinstance(msg, dict) and isinstance(msg.get("conversation_id"), str):
        return msg["conversation_id"]
    return None


def parse_sse_lines(resp: requests.Response) -> Generator[Dict[str, Any], None, None]:
    # Coze SSE 在未显式声明 charset 时，requests 可能按错误编码解码导致中文乱码。
    # 这里统一按 UTF-8 解码，避免出现 "ä½ å¥½" 这类 mojibake。
    for raw in resp.iter_lines(decode_unicode=False):
        if not raw:
            continue
        if isinstance(raw, bytes):
            line = raw.decode("utf-8", errors="replace").strip()
        else:
            line = str(raw).strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            obj = json.loads(payload)
            if isinstance(obj, dict):
                yield obj
        except Exception:
            continue


def build_cases(root: Dict[str, Any], project_id: str) -> List[Dict[str, Any]]:
    arr = root.get("cases")
    if not isinstance(arr, list):
        d = root.get("data")
        if isinstance(d, dict):
            arr = d.get("cases")
    if not isinstance(arr, list):
        return []
    out = []
    for item in arr:
        if not isinstance(item, dict):
            continue
        name = str(item.get("caseName") or item.get("case_name") or "").strip()
        if not name:
            continue
        code = str(item.get("caseCode") or item.get("case_code") or "").strip() or f"AI-{uuid.uuid4().hex[:8].upper()}"
        out.append(
            {
                "tempId": str(uuid.uuid4()),
                "projectId": project_id,
                "caseName": name,
                "caseCode": code,
                "caseLevel": int(item.get("caseLevel") or item.get("case_level") or 3),
                "caseStatus": int(item.get("caseStatus") or item.get("case_status") or 1),
                "mindMapJson": item.get("mindMapJson") or item.get("mind_map_json"),
            }
        )
    return out


def extract_reply(root: Dict[str, Any]) -> str:
    if isinstance(root.get("reply"), str):
        return root["reply"]
    if isinstance(root.get("result"), str):
        return root["result"]
    d = root.get("data")
    if isinstance(d, dict):
        for k in ("reply", "result", "output"):
            if isinstance(d.get(k), str):
                return d[k]
        text = _coerce_text(d.get("content"))
        if text:
            return text
    text = _coerce_text(root.get("content"))
    return text


def workflow_payload(body: Dict[str, Any], workflow_id: str) -> Dict[str, Any]:
    params: Dict[str, Any] = {
        "case_level": int(body.get("caseLevel") or 3),
        "scene_type": [int(x) for x in (body.get("sceneType") or []) if x is not None],
    }
    if body.get("documentUrl"):
        params["input"] = str(body["documentUrl"]).strip()
    if body.get("documentBase64"):
        params["document_base64"] = body["documentBase64"]
        params["document_name"] = body.get("documentName") or "document"
    msgs = body.get("messages") or []
    if msgs and isinstance(msgs[-1], dict) and str(msgs[-1].get("role", "")).lower() == "user":
        params["user_prompt"] = msgs[-1].get("content") or ""
    return {"workflow_id": workflow_id, "parameters": params}


def agent_payload(
    body: Dict[str, Any],
    bot_id: str,
    user_id: int,
    conversation_id: Optional[str],
) -> Dict[str, Any]:
    msgs = []
    for m in body.get("messages") or []:
        if not isinstance(m, dict):
            continue
        role = "assistant" if str(m.get("role", "")).lower() == "assistant" else "user"
        msgs.append(
            {
                "content": str(m.get("content") or ""),
                "content_type": "text",
                "role": role,
                "type": "answer" if role == "assistant" else "question",
            }
        )
    params: Dict[str, Any] = {
        "case_level": int(body.get("caseLevel") or 3),
        "scene_type": [int(x) for x in (body.get("sceneType") or []) if x is not None],
    }
    if body.get("workflowContextJson"):
        params["workflow_context"] = body["workflowContextJson"]
    if body.get("documentBase64"):
        params["document_base64"] = body["documentBase64"]
        params["document_name"] = body.get("documentName") or ""
    out: Dict[str, Any] = {
        "bot_id": bot_id,
        "user_id": str(user_id),
        "stream": True,
        "additional_messages": msgs,
        "parameters": params,
    }
    if conversation_id:
        out["conversation_id"] = conversation_id
    return out


def parse_workflow_response(resp: requests.Response, project_id: str) -> Tuple[str, List[Dict[str, Any]]]:
    content_type = resp.headers.get("Content-Type", "").lower()
    if "text/event-stream" in content_type:
        texts: List[str] = []
        nodes: List[Dict[str, Any]] = []
        for node in parse_sse_lines(resp):
            nodes.append(node)
            d = extract_delta_text(node)
            if d:
                texts.append(d)
        reply = "".join(texts).strip()
        for node in reversed(nodes):
            if not reply:
                reply = extract_reply(node).strip()
            cases = build_cases(node, project_id)
            if cases:
                return (reply or "（无文本内容）", cases)
        return (reply or "（无文本内容）", [])
    raw = resp.json() if resp.content else {}
    return (extract_reply(raw) or "（无文本内容）", build_cases(raw, project_id))
