from django.db import models


class SysUser(models.Model):
    user_id = models.BigAutoField(primary_key=True)
    username = models.CharField(max_length=64, unique=True)
    password = models.CharField(max_length=128)
    real_name = models.CharField(max_length=32, null=True, blank=True)
    status = models.SmallIntegerField(default=1)
    del_flag = models.SmallIntegerField(default=0)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sys_user"


class TestProject(models.Model):
    project_id = models.BigAutoField(primary_key=True)
    project_name = models.CharField(max_length=64, unique=True)
    project_code = models.CharField(max_length=64, unique=True)
    project_desc = models.CharField(max_length=512, null=True, blank=True)
    status = models.SmallIntegerField(default=1)
    del_flag = models.SmallIntegerField(default=0)
    create_by = models.BigIntegerField()
    create_time = models.DateTimeField(auto_now_add=True)
    update_by = models.BigIntegerField(null=True, blank=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "test_project"


class TestProjectUser(models.Model):
    id = models.BigAutoField(primary_key=True)
    project_id = models.BigIntegerField()
    user_id = models.BigIntegerField()
    project_role = models.SmallIntegerField(default=2)
    create_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "test_project_user"
        unique_together = ("project_id", "user_id")


class TestFolder(models.Model):
    folder_id = models.BigAutoField(primary_key=True)
    project_id = models.BigIntegerField()
    parent_id = models.BigIntegerField(null=True, blank=True)
    folder_name = models.CharField(max_length=255)
    del_flag = models.SmallIntegerField(default=0)
    create_by = models.BigIntegerField()
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "test_folder"


class TestCase(models.Model):
    case_id = models.BigAutoField(primary_key=True)
    project_id = models.BigIntegerField()
    case_code = models.CharField(max_length=64)
    case_name = models.CharField(max_length=255)
    case_type = models.SmallIntegerField(default=1)
    case_level = models.SmallIntegerField(default=3)
    case_status = models.SmallIntegerField(default=1)
    folder_path = models.CharField(max_length=512, default="/")
    folder_id = models.BigIntegerField(null=True, blank=True)
    mind_map_json = models.TextField(null=True, blank=True)
    del_flag = models.SmallIntegerField(default=0)
    create_by = models.BigIntegerField()
    create_time = models.DateTimeField(auto_now_add=True)
    update_by = models.BigIntegerField(null=True, blank=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "test_case"


class SysOperationLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    operator_id = models.BigIntegerField(null=True, blank=True)
    operator_name = models.CharField(max_length=64, null=True, blank=True)
    operation_time = models.DateTimeField(auto_now_add=True)
    operation_type = models.CharField(max_length=32)
    api_path = models.CharField(max_length=255)
    http_method = models.CharField(max_length=16)
    api_purpose = models.CharField(max_length=255)
    project_id = models.BigIntegerField(null=True, blank=True)
    file_name = models.CharField(max_length=255, null=True, blank=True)
    case_name = models.CharField(max_length=255, null=True, blank=True)
    upload_path = models.CharField(max_length=500, null=True, blank=True)
    status = models.CharField(max_length=16)
    error_message = models.CharField(max_length=500, null=True, blank=True)
    create_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sys_operation_log"


class AiChatSession(models.Model):
    id = models.BigAutoField(primary_key=True)
    session_key = models.CharField(max_length=36, unique=True)
    user_id = models.BigIntegerField()
    project_id = models.BigIntegerField()
    title = models.CharField(max_length=512, default="")
    messages_json = models.TextField(null=True, blank=True)
    workflow_context_json = models.TextField(null=True, blank=True)
    coze_conversation_id = models.CharField(max_length=128, null=True, blank=True)
    del_flag = models.SmallIntegerField(default=0)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ai_chat_session"
