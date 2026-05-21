from django.views.decorators.http import require_GET, require_http_methods
from apps.common.response import ok, fail
from apps.models import TestFolder, TestCase
from apps.views.helpers import parse_json, require_login
from apps.common.authz import assert_project_access


def _build_tree(project_id: int):
    folders = list(TestFolder.objects.filter(project_id=project_id, del_flag=0).order_by("create_time"))
    cases = list(TestCase.objects.filter(project_id=project_id, del_flag=0).order_by("create_time"))
    nodes = {}
    roots = []
    for f in folders:
        fid = f"f-{f.folder_id}"
        nodes[fid] = {"id": fid, "label": f.folder_name, "type": "folder", "children": [], "path": ""}
    for f in folders:
        node = nodes[f"f-{f.folder_id}"]
        node["path"] = "/" + f.folder_name if not f.parent_id else (nodes.get(f"f-{f.parent_id}", {}).get("path", "") + "/" + f.folder_name)
        if f.parent_id and f"f-{f.parent_id}" in nodes:
            nodes[f"f-{f.parent_id}"]["children"].append(node)
        else:
            roots.append(node)
    for c in cases:
        item = {"id": f"c-{c.case_id}", "label": c.case_name, "type": "file", "path": c.folder_path or "/", "caseId": str(c.case_id)}
        if c.folder_id and f"f-{c.folder_id}" in nodes:
            nodes[f"f-{c.folder_id}"]["children"].append(item)
        else:
            roots.append(item)
    for node in nodes.values():
        node["children"].sort(key=lambda x: (x.get("label") or "").lower())
    roots.sort(key=lambda x: (x.get("label") or "").lower())
    return roots


@require_GET
def folder_tree(request):
    auth = require_login(request)
    if auth:
        return auth
    pid = int((request.GET.get("projectId") or "0").strip())
    try:
        assert_project_access(request.user_obj, pid)
    except Exception as e:
        return fail(400, str(e))
    return ok(_build_tree(pid))


@require_http_methods(["POST"])
def create_folder(request):
    auth = require_login(request)
    if auth:
        return auth
    body = parse_json(request)
    project_id = int(str(body["projectId"]).strip())
    try:
        assert_project_access(request.user_obj, project_id)
    except Exception as e:
        return fail(400, str(e))
    name = (body.get("folderName") or "").strip()
    if not name:
        return fail(400, "目录名不能为空")
    parent_id = body.get("parentId")
    if parent_id:
        p = TestFolder.objects.filter(folder_id=int(parent_id), project_id=project_id, del_flag=0).first()
        if not p:
            return fail(400, "父文件夹不存在")
    dup = TestFolder.objects.filter(
        project_id=project_id,
        parent_id=int(parent_id) if parent_id else None,
        folder_name=name,
        del_flag=0,
    ).exists()
    if dup:
        return fail(400, "同级目录下名称已存在")
    f = TestFolder.objects.create(
        project_id=project_id,
        parent_id=int(parent_id) if parent_id else None,
        folder_name=name,
        create_by=request.user_obj.user_id,
    )
    return ok(str(f.folder_id))


@require_http_methods(["PUT", "DELETE"])
def folder_item(request, folder_id: str):
    auth = require_login(request)
    if auth:
        return auth
    folder = TestFolder.objects.filter(folder_id=int(folder_id), del_flag=0).first()
    if not folder:
        return fail(400, "文件夹不存在")
    try:
        assert_project_access(request.user_obj, folder.project_id)
    except Exception as e:
        return fail(400, str(e))
    if request.method == "PUT":
        new_name = (parse_json(request).get("folderName") or "").strip() or folder.folder_name
        dup = TestFolder.objects.filter(
            project_id=folder.project_id,
            parent_id=folder.parent_id,
            folder_name=new_name,
            del_flag=0,
        ).exclude(folder_id=folder.folder_id).exists()
        if dup:
            return fail(400, "同级目录下名称已存在")
        folder.folder_name = new_name
        folder.save(update_fields=["folder_name", "update_time"])
        return ok(None)
    if request.method == "DELETE":
        if TestFolder.objects.filter(parent_id=int(folder_id), del_flag=0).exists():
            return fail(400, "存在子目录，不能删除")
        if TestCase.objects.filter(folder_id=int(folder_id), del_flag=0).exists():
            return fail(400, "目录下存在用例，不能删除")
        folder.del_flag = 1
        folder.save(update_fields=["del_flag", "update_time"])
        return ok(None)
    return fail(405, "方法不允许")
