from django.views.decorators.http import require_GET
from apps.models import SysUser
from apps.common.response import ok


@require_GET
def list_users(_request):
    users = SysUser.objects.filter(status=1, del_flag=0).order_by("username")
    data = [
        {
            "userId": str(u.user_id),
            "username": u.username,
            "realName": u.real_name or u.username,
        }
        for u in users
    ]
    return ok(data)
