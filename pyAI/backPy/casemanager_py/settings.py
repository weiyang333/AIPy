from pathlib import Path
import os
import pymysql

pymysql.install_as_MySQLdb()

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _env(name: str, default=None, aliases=None):
    names = [name] + (aliases or [])
    for n in names:
        val = os.getenv(n)
        if val is not None and val != "":
            return val
    return default


_load_dotenv(BASE_DIR / ".env")

SECRET_KEY = _env("DJANGO_SECRET_KEY", "change-me-in-production")
DEBUG = _env("DJANGO_DEBUG", "true").lower() == "true"
ALLOWED_HOSTS = ["*"]
APP_NAME = _env("APP_NAME", "alsystem-case-manager")
SERVER_PORT = int(_env("SERVER_PORT", "8080"))

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "apps",
]

MIDDLEWARE = [
    "apps.common.cors.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "apps.common.jwt_auth.JwtAuthMiddleware",
    "apps.common.audit_log.OperationAuditLogMiddleware",
]

ROOT_URLCONF = "casemanager_py.urls"
TEMPLATES = []
WSGI_APPLICATION = "casemanager_py.wsgi.application"
ASGI_APPLICATION = "casemanager_py.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": _env("DB_ENGINE", "django.db.backends.mysql"),
        "NAME": _env("DB_NAME", "case_manager"),
        "USER": _env("DB_USER", "root"),
        "PASSWORD": _env("DATABASE_PASSWORD", "", aliases=["DB_PASSWORD"]),
        "HOST": _env("DB_HOST", "localhost"),
        "PORT": _env("DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = False
STATIC_URL = "/static/"

JWT_SECRET = _env("JWT_SECRET", "please-change-this-jwt-secret")
JWT_EXPIRE_SECONDS = int(_env("JWT_EXPIRE_SECONDS", "7200"))

# Java: alsystem.ai.*
AI_WORKFLOW_URL = _env("AI_WORKFLOW_URL", "https://api.coze.cn/v1/workflow/stream_run")
AI_AGENT_URL = _env("AI_AGENT_URL", "https://api.coze.cn/v3/chat")
AI_API_KEY = _env("COZI_API_KEY", "", aliases=["AI_API_KEY"])
AI_API_KEY_HEADER_NAME = _env("AI_API_KEY_HEADER_NAME", "Authorization")
AI_COZE_WORKFLOW_ID = _env("AI_COZE_WORKFLOW_ID", "7621188142721400838")
AI_COZE_BOT_ID = _env("AI_COZE_BOT_ID", "7621194831741943848")

# Java: alsystem.oss.*
OSS_ENABLED = _env("ALIYUN_OSS_ENABLED", "true").lower() == "true"
OSS_ENDPOINT = _env("ALIYUN_OSS_ENDPOINT", "")
OSS_ACCESS_KEY_ID = _env("ALIYUN_ACCESSKEY_ID", "", aliases=["ALIYUN_OSS_ACCESS_KEY_ID"])
OSS_ACCESS_KEY_SECRET = _env("ALIYUN_ACCESSKEY_SECRET", "", aliases=["ALIYUN_OSS_ACCESS_KEY_SECRET"])
OSS_BUCKET_NAME = _env("ALIYUN_OSS_BUCKET_NAME", "", aliases=["ALIYUN_OSS_BUCKET"])
OSS_OBJECT_PREFIX = _env("ALIYUN_OSS_OBJECT_PREFIX", "case-upload")
OSS_PUBLIC_URL_PREFIX = _env("ALIYUN_OSS_PUBLIC_URL_PREFIX", "")

# Java: spring.servlet.multipart.*
FILE_UPLOAD_MAX_MEMORY_SIZE = int(_env("FILE_UPLOAD_MAX_MEMORY_SIZE", str(50 * 1024 * 1024)))
DATA_UPLOAD_MAX_MEMORY_SIZE = int(_env("DATA_UPLOAD_MAX_MEMORY_SIZE", str(55 * 1024 * 1024)))
