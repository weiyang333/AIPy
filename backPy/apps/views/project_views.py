import uuid
from datetime import datetime, timedelta
from django.views.decorators.http import require_http_methods, require_GET
from django.db.models import Q
from django.db import transaction
from apps.common.response import ok, fail
from apps.models import TestProject, TestProjectUser, SysUser
from apps.views.helpers import parse_json, require_login
from apps.common.authz import assert_project_access, is_admin


def gen_bigint_id() -> int:
    # Keep IDs within signed BIGINT range to match MySQL BIGINT columns.
    return uuid.uuid4().int & ((1 << 63) - 1)


@require_GET
def list_projects(request):
    auth = require_login(request)
    if auth:
        return auth
    page_num = int(request.GET.get("pageNum", 1))
    page_size = int(request.GET.get("pageSize", 20))
    q = TestProject.objects.filter(del_flag=0).order_by("-create_time")
    if not is_admin(request.user_obj):
        my_pids = TestProjectUser.objects.filter(user_id=request.user_obj.user_id).values_list("project_id", flat=True)
        q = q.filter(project_id__in=list(my_pids))
    project_name = (request.GET.get("projectName") or "").strip()
    if project_name:
        q = q.filter(Q(project_name__icontains=project_name) | Q(project_code__icontains=project_name))
    if request.GET.get("status"):
        q = q.filter(status=int(request.GET["status"]))
    start_time = (request.GET.get("startTime") or "").strip()
    if start_time:
        try:
            start_dt = datetime.strptime(start_time, "%Y-%m-%d")
            q = q.filter(create_time__gte=start_dt)
        except ValueError:
            return fail(400, "startTime 格式错误，应为 yyyy-MM-dd")
    end_time = (request.GET.get("endTime") or "").strip()
    if end_time:
        try:
            end_dt = datetime.strptime(end_time, "%Y-%m-%d") + timedelta(days=1)
            q = q.filter(create_time__lt=end_dt)
        except ValueError:
            return fail(400, "endTime 格式错误，应为 yyyy-MM-dd")
    if request.GET.get("maintainerId"):
        mids = TestProjectUser.objects.filter(user_id=int(request.GET["maintainerId"])).values_list("project_id", flat=True)
        q = q.filter(project_id__in=list(mids))
    total = q.count()
    start = (page_num - 1) * page_size
    rows = list(q[start : start + page_size])
    data = []
    for p in rows:
        maintainers = list(TestProjectUser.objects.filter(project_id=p.project_id).values_list("user_id", flat=True))
        name_map = {
            x.user_id: (x.real_name or x.username)
            for x in SysUser.objects.filter(user_id__in=maintainers, del_flag=0)
        }
        data.append(
            {
                "projectId": str(p.project_id),
                "projectName": p.project_name,
                "projectCode": p.project_code,
                "projectDesc": p.project_desc or "",
                "status": p.status,
                "createTime": p.create_time.strftime("%Y-%m-%d %H:%M:%S"),
                "maintainerList": [{"userId": str(uid), "realName": name_map.get(uid, str(uid))} for uid in maintainers],
            }
        )
    return ok({"total": total, "list": data, "pageNum": page_num, "pageSize": page_size, "pages": (total + page_size - 1) // page_size})


@require_http_methods(["POST"])
def create_project(request):
    auth = require_login(request)
    if auth:
        return auth
    body = parse_json(request)
    name = (body.get("projectName") or "").strip()
    if not name:
        return fail(400, "项目名称不能为空")
    if TestProject.objects.filter(project_name=name, del_flag=0).exists():
        return fail(400, "项目名称已存在")
    raw_ids = body.get("maintainerIdList") or []
    if not isinstance(raw_ids, list):
        return fail(400, "maintainerIdList 参数格式错误")
    try:
        member_ids = {int(request.user_obj.user_id)} | {int(i) for i in raw_ids}
    except (TypeError, ValueError):
        return fail(400, "维护人ID格式错误")

    project_id = gen_bigint_id()
    with transaction.atomic():
        p = TestProject.objects.create(
            project_id=project_id,
            project_name=name,
            project_code=uuid.uuid4().hex,
            project_desc=(body.get("projectDesc") or "").strip() or None,
            create_by=request.user_obj.user_id,
        )
        # Always bind creator to the project for permission filtering.
        TestProjectUser.objects.get_or_create(
            project_id=project_id,
            user_id=int(request.user_obj.user_id),
            defaults={"id": gen_bigint_id(), "project_role": 2},
        )
        for uid in member_ids:
            if uid == int(request.user_obj.user_id):
                continue
            TestProjectUser.objects.get_or_create(
                project_id=project_id,
                user_id=uid,
                defaults={"id": gen_bigint_id(), "project_role": 2},
            )
    return ok(str(project_id))


@require_http_methods(["PUT"])
def update_project(request):
    auth = require_login(request)
    if auth:
        return auth
    body = parse_json(request)
    pid = int((body.get("projectId") or "0").strip())
    try:
        p = assert_project_access(request.user_obj, pid)
    except PermissionError as e:
        return fail(400, str(e))
    except ValueError as e:
        return fail(400, str(e))
    new_name = (body.get("projectName") or p.project_name).strip()
    if not new_name:
        return fail(400, "项目名称不能为空")
    dup = TestProject.objects.filter(project_name=new_name, del_flag=0).exclude(project_id=p.project_id).exists()
    if dup:
        return fail(400, "项目名称已存在")
    p.project_name = new_name
    p.project_desc = (body.get("projectDesc") or "").strip() or None
    p.update_by = request.user_obj.user_id
    p.save(update_fields=["project_name", "project_desc", "update_by", "update_time"])
    ids = set([str(request.user_obj.user_id)] + [str(i) for i in (body.get("maintainerIdList") or [])])
    TestProjectUser.objects.filter(project_id=p.project_id).delete()
    for uid in ids:
        TestProjectUser.objects.get_or_create(
            project_id=p.project_id,
            user_id=int(uid),
            defaults={"id": gen_bigint_id(), "project_role": 2},
        )
    return ok(None)


@require_http_methods(["DELETE"])
def delete_project(request, project_id: str):
    auth = require_login(request)
    if auth:
        return auth
    try:
        p = assert_project_access(request.user_obj, int(project_id))
    except PermissionError as e:
        return fail(400, str(e))
    except ValueError as e:
        return fail(400, str(e))
    TestProjectUser.objects.filter(project_id=p.project_id).delete()
    p.del_flag = 1
    p.update_by = request.user_obj.user_id
    p.save(update_fields=["del_flag", "update_by", "update_time"])
    return ok(None)


@require_GET
def project_detail(request, project_id: str):
    auth = require_login(request)
    if auth:
        return auth
    try:
        p = assert_project_access(request.user_obj, int(project_id))
    except PermissionError as e:
        return fail(400, str(e))
    except ValueError as e:
        return fail(400, str(e))
    maintainers = list(TestProjectUser.objects.filter(project_id=p.project_id).values_list("user_id", flat=True))
    name_map = {
        x.user_id: (x.real_name or x.username)
        for x in SysUser.objects.filter(user_id__in=maintainers, del_flag=0)
    }
    return ok(
        {
            "projectId": str(p.project_id),
            "projectName": p.project_name,
            "projectCode": p.project_code,
            "projectDesc": p.project_desc or "",
            "status": p.status,
            "createTime": p.create_time.strftime("%Y-%m-%d %H:%M:%S"),
            "maintainerList": [{"userId": str(uid), "realName": name_map.get(uid, str(uid))} for uid in maintainers],
        }
    )
