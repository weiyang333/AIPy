from apps.models import TestProject, TestProjectUser


def is_admin(user_obj) -> bool:
    if not user_obj:
        return False
    return str(getattr(user_obj, "username", "")).lower() == "admin"


def assert_project_access(user_obj, project_id: int):
    project = TestProject.objects.filter(project_id=project_id, del_flag=0).first()
    if not project:
        raise ValueError("项目不存在")
    if is_admin(user_obj):
        return project
    ok = TestProjectUser.objects.filter(project_id=project_id, user_id=user_obj.user_id).exists()
    if not ok:
        raise PermissionError("无权限访问该项目")
    return project
