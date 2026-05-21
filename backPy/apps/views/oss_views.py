from django.conf import settings
from urllib.parse import urlparse
from datetime import datetime
import os
import uuid
import oss2
from django.views.decorators.http import require_http_methods
from apps.common.response import ok, fail
from apps.views.helpers import require_login


def _make_bucket():
    auth = oss2.Auth(settings.OSS_ACCESS_KEY_ID, settings.OSS_ACCESS_KEY_SECRET)
    endpoint = settings.OSS_ENDPOINT
    if endpoint.startswith("https://"):
        endpoint = endpoint[len("https://") :]
    if endpoint.startswith("http://"):
        endpoint = endpoint[len("http://") :]
    return oss2.Bucket(auth, f"https://{endpoint}", settings.OSS_BUCKET_NAME)


def _public_url(key: str) -> str:
    prefix = (settings.OSS_PUBLIC_URL_PREFIX or "").strip().rstrip("/")
    if prefix:
        return f"{prefix}/{key}"
    endpoint = settings.OSS_ENDPOINT.rstrip("/")
    host = endpoint.replace("https://", "").replace("http://", "")
    return f"https://{settings.OSS_BUCKET_NAME}.{host}/{key}"


@require_http_methods(["POST"])
def upload_file(request):
    auth = require_login(request)
    if auth:
        return auth
    f = request.FILES.get("file")
    if not f:
        return fail(400, "文件为空")
    # 第一步先完成接口与配置迁移，具体阿里云上传在下一步接入 SDK。
    if not settings.OSS_ENABLED:
        return fail(400, "OSS未启用")
    if not settings.OSS_ENDPOINT or not settings.OSS_BUCKET_NAME:
        return fail(400, "OSS配置不完整")
    date_dir = datetime.now().strftime("%Y%m%d")
    ext = os.path.splitext(f.name)[1]
    key = f"{settings.OSS_OBJECT_PREFIX.strip('/')}/{date_dir}/{uuid.uuid4().hex}{ext}"
    try:
        bucket = _make_bucket()
        bucket.put_object(key, f.read())
    except Exception as e:
        return fail(400, f"上传OSS失败: {e}")
    return ok({"url": _public_url(key)})


@require_http_methods(["DELETE"])
def delete_file(request):
    auth = require_login(request)
    if auth:
        return auth
    _url = (request.GET.get("url") or "").strip()
    if not _url:
        return fail(400, "url不能为空")
    if not settings.OSS_ENABLED:
        return fail(400, "OSS未启用")
    if not settings.OSS_ENDPOINT or not settings.OSS_BUCKET_NAME:
        return fail(400, "OSS配置不完整")
    parsed = urlparse(_url)
    path = parsed.path.lstrip("/")
    prefix = settings.OSS_OBJECT_PREFIX.strip("/")
    if not path.startswith(prefix + "/") and path != prefix:
        return fail(400, "仅允许删除当前业务前缀下的对象")
    try:
        _make_bucket().delete_object(path)
    except Exception as e:
        return fail(400, f"删除OSS失败: {e}")
    return ok(None)
