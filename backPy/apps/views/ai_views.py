import json
import uuid
import requests
from django.conf import settings
from django.db.models import Max
from django.views.decorators.http import require_http_methods, require_GET
from django.http import StreamingHttpResponse, HttpResponse
from apps.common.response import ok, fail
from apps.models import AiChatSession
from apps.views.helpers import parse_json, require_login
from apps.common.authz import assert_project_access
from apps.common.coze_utils import (
    auth_headers,
    workflow_payload,
    agent_payload,
    parse_workflow_response,
    parse_sse_lines,
    extract_delta_text,
    extract_conversation_id,
    extract_reply,
    build_cases,
)
from apps.common.xmind_utils import markdown_to_xmind_bytes


SSE_CONTENT_TYPE_UTF8 = "text/event-stream; charset=utf-8"


def _next_ai_session_id() -> int:
    return (AiChatSession.objects.aggregate(v=Max("id")).get("v") or 0) + 1


@require_http_methods(["POST"])
def ai_chat(request):
    auth = require_login(request)
    if auth:
        return auth
    body = parse_json(request)
    session_id = body.get("sessionId")
    pid = int((body.get("projectId") or "0").strip())
    try:
        assert_project_access(request.user_obj, pid)
    except Exception as e:
        return fail(400, str(e))
    mode = str(body.get("mode") or "").strip().lower()
    if mode != "workflow":
        return fail(400, "请使用 /api/case/ai/chat/stream 调用 Agent 流式接口")
    if not settings.AI_WORKFLOW_URL or not settings.AI_COZE_WORKFLOW_ID:
        return fail(400, "AI 工作流服务未完成配置，请联系管理员")
    payload = workflow_payload(body, settings.AI_COZE_WORKFLOW_ID)
    try:
        resp = requests.post(
            settings.AI_WORKFLOW_URL,
            headers=auth_headers(settings.AI_API_KEY, settings.AI_API_KEY_HEADER_NAME),
            json=payload,
            stream=True,
            timeout=(30, 3600),
        )
    except Exception as e:
        return fail(400, f"调用 Coze 工作流失败：{e}")
    if resp.status_code < 200 or resp.status_code >= 300:
        return fail(400, f"AI 工作流调用失败（HTTP {resp.status_code}）")
    reply, cases = parse_workflow_response(resp, str(pid))
    if not session_id:
        session_id = str(uuid.uuid4())
        AiChatSession.objects.create(
            id=_next_ai_session_id(),
            session_key=session_id,
            user_id=request.user_obj.user_id,
            project_id=pid,
            title="新会话",
            messages_json=json.dumps(body.get("messages") or [], ensure_ascii=False),
        )
    else:
        s = AiChatSession.objects.filter(session_key=session_id, user_id=request.user_obj.user_id, project_id=pid, del_flag=0).first()
        if s:
            s.messages_json = json.dumps(body.get("messages") or [], ensure_ascii=False)
            s.save(update_fields=["messages_json", "update_time"])
    return ok({"reply": reply, "cases": cases, "sessionId": session_id})


@require_http_methods(["POST"])
def ai_chat_stream(request):
    auth = require_login(request)
    if auth:
        return auth

    body = parse_json(request)
    mode = str(body.get("mode") or "").strip().lower()
    if mode != "agent":
        return StreamingHttpResponse(
            iter([f"data: {json.dumps({'type': 'error', 'message': '流式接口仅支持agent'}, ensure_ascii=False)}\n\n"]),
            content_type=SSE_CONTENT_TYPE_UTF8,
        )
    pid = int((body.get("projectId") or "0").strip())
    try:
        assert_project_access(request.user_obj, pid)
    except Exception as e:
        return StreamingHttpResponse(
            iter([f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"]),
            content_type=SSE_CONTENT_TYPE_UTF8,
        )
    if not settings.AI_AGENT_URL or not settings.AI_COZE_BOT_ID:
        return StreamingHttpResponse(
            iter([f"data: {json.dumps({'type': 'error', 'message': 'AI Agent 服务未完成配置，请联系管理员'}, ensure_ascii=False)}\n\n"]),
            content_type=SSE_CONTENT_TYPE_UTF8,
        )
    conv_id = None
    sid = str(body.get("sessionId") or "").strip()
    if sid:
        s = AiChatSession.objects.filter(
            session_key=sid, user_id=request.user_obj.user_id, project_id=pid, del_flag=0
        ).first()
        if s and s.coze_conversation_id:
            conv_id = s.coze_conversation_id
    payload = agent_payload(body, settings.AI_COZE_BOT_ID, request.user_obj.user_id, conv_id)
    try:
        upstream = requests.post(
            settings.AI_AGENT_URL,
            headers=auth_headers(settings.AI_API_KEY, settings.AI_API_KEY_HEADER_NAME),
            json=payload,
            stream=True,
            timeout=(30, 600),
        )
    except Exception as e:
        return StreamingHttpResponse(
            iter([f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"]),
            content_type=SSE_CONTENT_TYPE_UTF8,
        )
    if upstream.status_code < 200 or upstream.status_code >= 300:
        return StreamingHttpResponse(
            iter(
                [
                    f"data: {json.dumps({'type': 'error', 'message': f'AI Agent 调用失败（HTTP {upstream.status_code}）'}, ensure_ascii=False)}\n\n"
                ]
            ),
            content_type=SSE_CONTENT_TYPE_UTF8,
        )

    def gen():
        full_text_parts = []
        data_nodes = []
        cid = conv_id
        for node in parse_sse_lines(upstream):
            data_nodes.append(node)
            x = extract_conversation_id(node)
            if x:
                cid = x
            delta = extract_delta_text(node)
            if delta:
                full_text_parts.append(delta)
                yield "data: " + json.dumps({"type": "delta", "text": delta}, ensure_ascii=False) + "\n\n"
        reply = "".join(full_text_parts).strip()
        cases = []
        for node in reversed(data_nodes):
            if not reply:
                reply = extract_reply(node).strip()
            cases = build_cases(node, str(pid))
            if cases:
                break
        reply = reply or "（无文本内容）"

        session_id = sid or str(uuid.uuid4())
        session = AiChatSession.objects.filter(
            session_key=session_id, user_id=request.user_obj.user_id, project_id=pid, del_flag=0
        ).first()
        messages = body.get("messages") or []
        messages.append({"role": "assistant", "content": reply})
        if session:
            session.messages_json = json.dumps(messages, ensure_ascii=False)
            session.coze_conversation_id = cid
            session.save(update_fields=["messages_json", "coze_conversation_id", "update_time"])
        else:
            AiChatSession.objects.create(
                id=_next_ai_session_id(),
                session_key=session_id,
                user_id=request.user_obj.user_id,
                project_id=pid,
                title="新会话",
                messages_json=json.dumps(messages, ensure_ascii=False),
                coze_conversation_id=cid,
            )
        yield "data: " + json.dumps(
            {"type": "done", "reply": reply, "cases": cases, "sessionId": session_id},
            ensure_ascii=False,
        ) + "\n\n"

    return StreamingHttpResponse(gen(), content_type=SSE_CONTENT_TYPE_UTF8)


@require_http_methods(["GET", "POST"])
def sessions_root(request):
    auth = require_login(request)
    if auth:
        return auth
    if request.method == "GET":
        pid = int((request.GET.get("projectId") or "0").strip())
        try:
            assert_project_access(request.user_obj, pid)
        except Exception as e:
            return fail(400, str(e))
        rows = AiChatSession.objects.filter(
            user_id=request.user_obj.user_id,
            project_id=pid,
            del_flag=0,
        ).order_by("-update_time")
        return ok(
            [
                {
                    "sessionId": x.session_key,
                    "title": x.title or "新会话",
                    "updateTime": x.update_time.strftime("%Y-%m-%d %H:%M:%S"),
                }
                for x in rows
            ]
        )
    if request.method == "POST":
        pid = parse_json(request).get("projectId")
        try:
            assert_project_access(request.user_obj, int(str(pid).strip()))
        except Exception as e:
            return fail(400, str(e))
        sid = str(uuid.uuid4())
        AiChatSession.objects.create(
            id=_next_ai_session_id(),
            session_key=sid,
            user_id=request.user_obj.user_id,
            project_id=int(str(pid).strip()),
            title="新会话",
            messages_json="[]",
        )
        return ok({"sessionId": sid})
    return fail(405, "方法不允许")


@require_GET
def session_detail(request, session_id: str):
    auth = require_login(request)
    if auth:
        return auth
    pid = int((request.GET.get("projectId") or "0").strip())
    try:
        assert_project_access(request.user_obj, pid)
    except Exception as e:
        return fail(400, str(e))
    s = AiChatSession.objects.filter(
        session_key=session_id,
        user_id=request.user_obj.user_id,
        project_id=pid,
        del_flag=0,
    ).first()
    if not s:
        return fail(400, "会话不存在")
    return ok(
        {
            "sessionId": s.session_key,
            "title": s.title or "新会话",
            "messages": json.loads(s.messages_json or "[]"),
            "workflowContextJson": s.workflow_context_json,
            "updateTime": s.update_time.strftime("%Y-%m-%d %H:%M:%S"),
        }
    )


@require_http_methods(["POST"])
def download_xmind(request):
    auth = require_login(request)
    if auth:
        return auth
    body = parse_json(request)
    md = str(body.get("mdContent") or "")
    try:
        data = markdown_to_xmind_bytes(md)
    except Exception as e:
        return fail(400, str(e))
    resp = HttpResponse(data, content_type="application/octet-stream")
    resp["Content-Disposition"] = "attachment; filename=map.xmind"
    return resp
