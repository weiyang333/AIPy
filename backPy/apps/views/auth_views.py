from django.views.decorators.http import require_POST
from django.contrib.auth.hashers import check_password
from django.db.models import Max
from django.db import transaction
from apps.models import SysUser
from apps.common.jwt_auth import create_token
from apps.common.response import ok, fail
from apps.views.helpers import parse_json
from django.conf import settings


def _login_vo(user: SysUser):
    token = create_token(user.user_id, user.username)
    return {
        "token": token,
        "refreshToken": token,
        "expiresIn": settings.JWT_EXPIRE_SECONDS,
        "userInfo": {
            "userId": str(user.user_id),
            "username": user.username,
            "realName": user.real_name or user.username,
            "roles": ["admin"] if user.username == "admin" else ["user"],
            "permissions": ["*:*:*"],
        },
    }


def _verify_password(raw_password: str, stored_password: str) -> bool:
    # Java 版本使用明文密码；这里优先明文匹配，同时兼容历史 Django 哈希值。
    if (stored_password or "") == raw_password:
        return True
    if (stored_password or "").startswith(("pbkdf2_", "argon2$", "bcrypt$", "scrypt$")):
        try:
            return check_password(raw_password, stored_password)
        except Exception:
            return False
    return False


@require_POST
def register(request):
    body = parse_json(request)
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    if not username or not password:
        return fail(400, "用户名或密码不能为空")
    if SysUser.objects.filter(username=username, del_flag=0).exists():
        return fail(400, "用户名已存在")
    with transaction.atomic():
        next_user_id = (SysUser.objects.aggregate(v=Max("user_id")).get("v") or 0) + 1
        SysUser.objects.create(
            user_id=next_user_id,
            username=username,
            # 对齐 Java（PlainTextPasswordEncoder）：数据库按明文存储与校验
            password=password,
            real_name=(body.get("realName") or "").strip() or None,
            status=1,
        )
    # 某些库表会在写入时改写主键，重新读取确保返回 userId 正确。
    user = SysUser.objects.filter(username=username, del_flag=0).first()
    return ok(_login_vo(user), "注册成功")


@require_POST
def login(request):
    body = parse_json(request)
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    user = SysUser.objects.filter(username=username, del_flag=0).first()
    if not user or not _verify_password(password, user.password):
        return fail(400, "用户名或密码错误")
    if user.status == 0:
        return fail(400, "用户不可用")
    return ok(_login_vo(user), "登录成功")


@require_POST
def logout(request):
    if not getattr(request, "user_obj", None):
        return fail(401, "未登录或登录已过期")
    return ok(None)
