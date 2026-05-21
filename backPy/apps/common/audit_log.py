import json
from datetime import datetime
from django.http import HttpRequest
from apps.models import SysOperationLog


AUDIT_META = {
    "/api/project/create": ("新增", "创建测试项目"),
    "/api/project/update": ("修改", "修改项目基础信息"),
    "/api/case/update": ("修改", "编辑项目文件内容"),
    "/api/case/upload/xmind": ("上传", "上传XMind用例并落库"),
    "/api/case/ai/chat": ("AI生成", "工作流生成测试用例"),
    "/api/case/ai/chat/stream": ("AI生成", "Agent修改并生成测试用例"),
}


def _tracked(path: str) -> bool:
    return path in AUDIT_META or path.startswith("/api/project/delete/")


def _safe_json_bytes(data: bytes):
    try:
        return json.loads(data.decode("utf-8"))
    except Exception:
        return None


class OperationAuditLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest):
        path = request.path
        if not _tracked(path):
            return self.get_response(request)
        body = {}
        if request.method in ("POST", "PUT"):
            body = _safe_json_bytes(request.body) or {}
        try:
            response = self.get_response(request)
            status = "SUCCESS"
            error_message = None
            payload = None
            if hasattr(response, "content"):
                payload = _safe_json_bytes(response.content)
                if isinstance(payload, dict) and int(payload.get("code", 200)) != 200:
                    status = "FAIL"
                    error_message = str(payload.get("msg") or "")[:500] or None
            self._write_log(request, path, body, payload, status, error_message)
            return response
        except Exception as e:
            self._write_log(request, path, body, None, "FAIL", str(e)[:500])
            raise

    def _write_log(self, request, path, body, payload, status, error_message):
        op, purpose = AUDIT_META.get(path, ("删除", "删除指定项目") if path.startswith("/api/project/delete/") else ("", ""))
        row = SysOperationLog(
            operation_time=datetime.now(),
            operation_type=op,
            api_path=path,
            http_method=request.method,
            api_purpose=purpose,
            status=status,
            error_message=error_message,
        )
        me = getattr(request, "user_obj", None)
        if me:
            row.operator_id = me.user_id
            row.operator_name = me.real_name or me.username
        if path == "/api/project/update" and body.get("projectId"):
            row.project_id = int(str(body.get("projectId")).strip())
        if path.startswith("/api/project/delete/"):
            raw = path.rsplit("/", 1)[-1].strip()
            row.project_id = int(raw) if raw.isdigit() else None
        if path == "/api/case/update" and body.get("caseName"):
            row.file_name = str(body.get("caseName"))[:255]
        if path in ("/api/case/ai/chat", "/api/case/ai/chat/stream"):
            pid = body.get("projectId")
            if pid and str(pid).strip().isdigit():
                row.project_id = int(str(pid).strip())
            messages = body.get("messages") or []
            if isinstance(messages, list):
                for m in messages:
                    if isinstance(m, dict) and str(m.get("role", "")).lower() == "user" and m.get("content"):
                        row.case_name = str(m.get("content"))[:255]
                        break
        if path == "/api/case/upload/xmind" and isinstance(payload, dict):
            data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
            if data.get("projectId") and str(data["projectId"]).isdigit():
                row.project_id = int(str(data["projectId"]))
            if data.get("caseName"):
                row.case_name = str(data["caseName"])[:255]
            if data.get("url"):
                row.upload_path = str(data["url"])[:500]
        try:
            row.save()
        except Exception:
            pass
