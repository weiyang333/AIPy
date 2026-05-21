from django.http import JsonResponse


def ok(data=None, msg="操作成功"):
    return JsonResponse({"code": 200, "msg": msg, "data": data}, json_dumps_params={"ensure_ascii": False})


def fail(code=400, msg="请求失败"):
    return JsonResponse({"code": code, "msg": msg, "data": None}, status=200, json_dumps_params={"ensure_ascii": False})
