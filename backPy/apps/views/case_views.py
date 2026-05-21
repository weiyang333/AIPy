import json
import uuid
import zipfile
import csv
from io import BytesIO
from io import StringIO
from typing import Any, Dict, List
from django.db.models import Max
from django.views.decorators.http import require_GET, require_http_methods
from django.http import HttpResponse
from apps.common.response import ok, fail
from apps.models import TestCase, TestFolder
from apps.views.helpers import parse_json, require_login
from apps.common.authz import assert_project_access


def _build_folder_full_path(folder: TestFolder) -> str:
    if not folder.parent_id:
        return "/" + folder.folder_name
    p = TestFolder.objects.filter(folder_id=folder.parent_id, del_flag=0).first()
    if not p:
        return "/" + folder.folder_name
    return _build_folder_full_path(p) + "/" + folder.folder_name


def _next_case_id() -> int:
    return (TestCase.objects.aggregate(v=Max("case_id")).get("v") or 0) + 1


def _extract_children(topic: Dict[str, Any]) -> List[Dict[str, Any]]:
    children = topic.get("children")
    if isinstance(children, dict):
        attached = children.get("attached")
        if isinstance(attached, list):
            return [x for x in attached if isinstance(x, dict)]
        topics = children.get("topics")
        if isinstance(topics, list):
            return [x for x in topics if isinstance(x, dict)]
    if isinstance(children, list):
        return [x for x in children if isinstance(x, dict)]
    topics = topic.get("topics")
    if isinstance(topics, list):
        return [x for x in topics if isinstance(x, dict)]
    return []


def _to_mind_elixir_node(topic: Dict[str, Any], fallback_topic: str = "用例") -> Dict[str, Any]:
    node_id = str(topic.get("id") or uuid.uuid4().hex)
    node_topic = str(topic.get("title") or "").strip() or fallback_topic
    return {
        "id": node_id,
        "topic": node_topic,
        "children": [_to_mind_elixir_node(child, "用例") for child in _extract_children(topic)],
    }


def _parse_xmind_to_mind_json(file_bytes: bytes, fallback_case_name: str) -> str:
    try:
        with zipfile.ZipFile(BytesIO(file_bytes)) as zf:
            if "content.json" not in zf.namelist():
                raise ValueError("XMind 文件缺少 content.json")
            payload = zf.read("content.json").decode("utf-8")
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"读取 XMind 内容失败：{e}")

    try:
        root = json.loads(payload)
    except Exception as e:
        raise ValueError(f"解析 XMind 内容失败：{e}")

    sheet = root[0] if isinstance(root, list) and root else root
    if not isinstance(sheet, dict):
        sheet = {}
    root_topic = sheet.get("rootTopic") if isinstance(sheet.get("rootTopic"), dict) else sheet
    if not isinstance(root_topic, dict):
        root_topic = {}

    out = {
        "nodeData": _to_mind_elixir_node(root_topic, fallback_case_name or "XMind用例"),
        "source": "xmind",
    }
    return json.dumps(out, ensure_ascii=False)


@require_GET
def list_cases(request):
    auth = require_login(request)
    if auth:
        return auth
    page_num = int(request.GET.get("pageNum", 1))
    page_size = int(request.GET.get("pageSize", 20))
    pid = int(request.GET.get("projectId", 0))
    try:
        assert_project_access(request.user_obj, pid)
    except Exception as e:
        return fail(400, str(e))
    q = TestCase.objects.filter(project_id=pid, del_flag=0).order_by("-create_time")
    if request.GET.get("caseName"):
        q = q.filter(case_name__icontains=request.GET["caseName"])
    if request.GET.get("caseLevel"):
        q = q.filter(case_level=int(request.GET["caseLevel"]))
    if request.GET.get("caseStatus"):
        q = q.filter(case_status=int(request.GET["caseStatus"]))
    if request.GET.get("folderPath"):
        q = q.filter(folder_path=request.GET["folderPath"])
    total = q.count()
    rows = q[(page_num - 1) * page_size : page_num * page_size]
    return ok(
        {
            "total": total,
            "pageNum": page_num,
            "pageSize": page_size,
            "pages": (total + page_size - 1) // page_size,
            "list": [
                {
                    "caseId": str(c.case_id),
                    "projectId": str(c.project_id),
                    "caseName": c.case_name,
                    "caseCode": c.case_code,
                    "caseLevel": c.case_level,
                    "caseStatus": c.case_status,
                    "createTime": c.create_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "folderPath": c.folder_path,
                }
                for c in rows
            ],
        }
    )


@require_http_methods(["POST"])
def create_case(request):
    auth = require_login(request)
    if auth:
        return auth
    body = parse_json(request)
    pid = int(body["projectId"])
    try:
        assert_project_access(request.user_obj, pid)
    except Exception as e:
        return fail(400, str(e))
    dup = TestCase.objects.filter(project_id=pid, case_code=(body.get("caseCode") or "").strip(), del_flag=0).exists()
    if dup:
        return fail(400, "项目内用例编号已存在")
    folder_id = int(body["folderId"]) if body.get("folderId") else None
    folder_path = (body.get("folderPath") or "/").strip() or "/"
    if folder_id:
        folder = TestFolder.objects.filter(folder_id=folder_id, project_id=pid, del_flag=0).first()
        if not folder:
            return fail(400, "文件夹不存在")
        folder_path = _build_folder_full_path(folder)
    c = TestCase.objects.create(
        case_id=_next_case_id(),
        project_id=pid,
        case_name=(body.get("caseName") or "").strip(),
        case_code=(body.get("caseCode") or "").strip(),
        case_level=int(body.get("caseLevel") or 3),
        case_status=1,
        folder_path=folder_path,
        folder_id=folder_id,
        mind_map_json=body.get("mdContent") or body.get("mindMapJson") or "{\"nodeData\":{\"topic\":\"新用例\",\"id\":\"root\",\"children\":[]}}",
        create_by=request.user_obj.user_id,
    )
    return ok(str(c.case_id))


@require_http_methods(["PUT"])
def update_case(request):
    auth = require_login(request)
    if auth:
        return auth
    body = parse_json(request)
    c = TestCase.objects.filter(case_id=int(body["caseId"]), del_flag=0).first()
    if not c:
        return fail(400, "用例不存在")
    try:
        assert_project_access(request.user_obj, c.project_id)
    except Exception as e:
        return fail(400, str(e))
    if body.get("caseName"):
        c.case_name = body["caseName"].strip()
    if body.get("mindMapJson"):
        c.mind_map_json = body["mindMapJson"]
    c.update_by = request.user_obj.user_id
    c.save(update_fields=["case_name", "mind_map_json", "update_by", "update_time"])
    return ok(None)


@require_http_methods(["GET", "DELETE"])
def case_item(request, case_id: str):
    auth = require_login(request)
    if auth:
        return auth
    c = TestCase.objects.filter(case_id=int(case_id), del_flag=0).first()
    if not c:
        return fail(400, "用例不存在")
    try:
        assert_project_access(request.user_obj, c.project_id)
    except Exception as e:
        return fail(400, str(e))
    if request.method == "GET":
        return ok(
            {
                "caseId": str(c.case_id),
                "projectId": str(c.project_id),
                "caseName": c.case_name,
                "caseCode": c.case_code,
                "caseLevel": c.case_level,
                "caseStatus": c.case_status,
                "folderPath": c.folder_path,
                "mindMapJson": c.mind_map_json or "{}",
                "createTime": c.create_time.strftime("%Y-%m-%d %H:%M:%S"),
                "updateTime": c.update_time.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
    if request.method == "DELETE":
        c.del_flag = 1
        c.update_by = request.user_obj.user_id
        c.save(update_fields=["del_flag", "update_by", "update_time"])
        return ok(None)
    return fail(405, "方法不允许")


@require_http_methods(["POST"])
def upload_xmind(request):
    auth = require_login(request)
    if auth:
        return auth
    f = request.FILES.get("file")
    if not f or not f.name.lower().endswith(".xmind"):
        return fail(400, "仅支持 .xmind 文件上传")
    pid = int(request.POST.get("projectId", 0))
    try:
        assert_project_access(request.user_obj, pid)
    except Exception as e:
        return fail(400, str(e))
    folder_id_raw = (request.POST.get("folderId") or "").replace("f-", "").strip()
    folder_id = int(folder_id_raw) if folder_id_raw else None
    folder_path = "/"
    if folder_id:
        folder = TestFolder.objects.filter(folder_id=folder_id, project_id=pid, del_flag=0).first()
        if not folder:
            return fail(400, "文件夹不存在")
        folder_path = _build_folder_full_path(folder)
    case_name = f.name.rsplit(".", 1)[0].strip() or "XMind用例"
    try:
        file_bytes = f.read()
        mind_json = _parse_xmind_to_mind_json(file_bytes, case_name)
    except ValueError as e:
        return fail(400, str(e))
    except Exception as e:
        return fail(400, f"解析 XMind 失败：{e}")
    for _ in range(5):
        code = f"XMIND-{uuid.uuid4().hex[:8].upper()}"
        if not TestCase.objects.filter(project_id=pid, case_code=code, del_flag=0).exists():
            break
    else:
        code = f"XMIND-{int(uuid.uuid1().time)}"
    c = TestCase.objects.create(
        case_id=_next_case_id(),
        project_id=pid,
        case_code=code,
        case_name=case_name,
        case_level=3,
        case_status=1,
        folder_path=folder_path,
        folder_id=folder_id,
        mind_map_json=mind_json,
        create_by=request.user_obj.user_id,
    )
    return ok(
        {
            "url": "",
            "projectId": str(pid),
            "folderId": str(folder_id) if folder_id else None,
            "folderPath": folder_path,
            "originalFileName": f.name,
            "caseId": str(c.case_id),
            "caseCode": c.case_code,
            "caseName": c.case_name,
        }
    )


@require_http_methods(["GET"])
def import_template(_request):
    content = "projectId,caseCode,caseName,folderPath,caseLevel,mdContent\n"
    resp = HttpResponse(content, content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = "attachment; filename=case-import-template.csv"
    return resp


@require_http_methods(["POST"])
def batch_import(request):
    auth = require_login(request)
    if auth:
        return auth
    file = request.FILES.get("file")
    if not file:
        return fail(400, "文件为空")
    text = file.read().decode("utf-8-sig", errors="ignore")
    reader = csv.DictReader(StringIO(text))
    success = 0
    fails = []
    for idx, row in enumerate(reader, start=2):
        try:
            pid = int(str(row.get("projectId") or "").strip())
            assert_project_access(request.user_obj, pid)
            code = str(row.get("caseCode") or "").strip()
            name = str(row.get("caseName") or "").strip()
            if not code or not name:
                raise ValueError("caseCode/caseName不能为空")
            if TestCase.objects.filter(project_id=pid, case_code=code, del_flag=0).exists():
                raise ValueError("项目内用例编号已存在")
            folder_path = str(row.get("folderPath") or "/").strip() or "/"
            case_level = int(str(row.get("caseLevel") or "3").strip() or "3")
            md = str(row.get("mdContent") or "").strip() or "{\"nodeData\":{\"topic\":\"新用例\",\"id\":\"root\",\"children\":[]}}"
            TestCase.objects.create(
                case_id=_next_case_id(),
                project_id=pid,
                case_code=code,
                case_name=name,
                case_type=1,
                case_level=case_level,
                case_status=1,
                folder_path=folder_path,
                mind_map_json=md,
                create_by=request.user_obj.user_id,
            )
            success += 1
        except Exception as e:
            fails.append({"row": idx, "reason": str(e)})
    return ok({"successCount": success, "failCount": len(fails), "failDetails": fails})
