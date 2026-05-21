import jwt
from datetime import datetime, timedelta
from django.conf import settings
from django.http import HttpRequest
from apps.models import SysUser


OPEN_PATHS = {
    "/api/auth/login",
    "/api/auth/register",
}


def create_token(user_id: int, username: str) -> str:
    payload = {
        "sub": str(user_id),
        "username": username,
        "exp": datetime.utcnow() + timedelta(seconds=settings.JWT_EXPIRE_SECONDS),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


class JwtAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest):
        request.user_obj = None
        if request.path.startswith("/api/") and request.path not in OPEN_PATHS:
            auth = request.META.get("HTTP_AUTHORIZATION", "")
            if auth.startswith("Bearer "):
                token = auth[7:]
                try:
                    data = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
                    request.user_obj = SysUser.objects.filter(user_id=int(data["sub"]), del_flag=0).first()
                except Exception:
                    request.user_obj = None
        return self.get_response(request)
