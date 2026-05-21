from django.views.decorators.http import require_GET
from datetime import datetime
from apps.common.response import ok
from apps.models import SysOperationLog
from apps.views.helpers import require_login


@require_GET
def list_logs(request):
    auth = require_login(request)
    if auth:
        return auth
    page_num = int(request.GET.get("pageNum", 1))
    page_size = int(request.GET.get("pageSize", 20))
    q = SysOperationLog.objects.all().order_by("-operation_time")
    if request.GET.get("operatorName"):
        q = q.filter(operator_name__icontains=request.GET["operatorName"])
    if request.GET.get("operationType"):
        q = q.filter(operation_type=request.GET["operationType"])
    if request.GET.get("apiPath"):
        q = q.filter(api_path__icontains=request.GET["apiPath"])
    if request.GET.get("status"):
        q = q.filter(status=request.GET["status"])
    if request.GET.get("startTime"):
        st = request.GET["startTime"].strip()
        if len(st) == 10:
            st = f"{st} 00:00:00"
        try:
            q = q.filter(operation_time__gte=datetime.strptime(st, "%Y-%m-%d %H:%M:%S"))
        except Exception:
            pass
    if request.GET.get("endTime"):
        et = request.GET["endTime"].strip()
        if len(et) == 10:
            et = f"{et} 23:59:59"
        try:
            q = q.filter(operation_time__lte=datetime.strptime(et, "%Y-%m-%d %H:%M:%S"))
        except Exception:
            pass
    total = q.count()
    rows = q[(page_num - 1) * page_size : page_num * page_size]
    data = [
        {
            "id": str(x.id),
            "operatorName": x.operator_name,
            "operationTime": x.operation_time.strftime("%Y-%m-%d %H:%M:%S"),
            "operationType": x.operation_type,
            "apiPath": x.api_path,
            "httpMethod": x.http_method,
            "apiPurpose": x.api_purpose,
            "projectId": str(x.project_id) if x.project_id else None,
            "fileName": x.file_name,
            "caseName": x.case_name,
            "uploadPath": x.upload_path,
            "status": x.status,
            "errorMessage": x.error_message,
        }
        for x in rows
    ]
    return ok({"total": total, "list": data, "pageNum": page_num, "pageSize": page_size, "pages": (total + page_size - 1) // page_size})
