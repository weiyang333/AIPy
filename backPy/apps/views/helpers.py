import json
from django.http import HttpRequest
from apps.common.response import fail


def require_login(request: HttpRequest):
    if not getattr(request, "user_obj", None):
        return fail(401, "未登录或登录已过期")
    return None


def parse_json(request: HttpRequest):
    if not request.body:
        return {}
    return json.loads(request.body.decode("utf-8"))
