<template>
  <div class="register-wrap">
    <el-card class="card">
      <h2>注册账号</h2>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent>
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" autocomplete="username" />
        </el-form-item>
        <el-form-item label="姓名（选填）" prop="realName">
          <el-input v-model="form.realName" autocomplete="name" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password autocomplete="new-password" />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input v-model="form.confirmPassword" type="password" show-password autocomplete="new-password" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" style="width: 100%" @click="submit">注册</el-button>
        </el-form-item>
      </el-form>
      <div class="foot">
        <router-link to="/login">已有账号？去登录</router-link>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage } from 'element-plus'
import { register } from '@/api/modules/auth'
import { useUserStore } from '@/store/modules/user'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({
  username: '',
  realName: '',
  password: '',
  confirmPassword: '',
})

const rules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    {
      validator: (_r, v, cb) => {
        if (v !== form.password) {
          cb(new Error('两次输入的密码不一致'))
        } else {
          cb()
        }
      },
      trigger: 'blur',
    },
  ],
}

async function submit() {
  await formRef.value?.validate()
  loading.value = true
  try {
    const data = await register({
      username: form.username.trim(),
      password: form.password,
      realName: form.realName.trim() || undefined,
    })
    userStore.setSession(data.token, data.userInfo)
    ElMessage.success('注册成功')
    router.replace('/project')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.register-wrap {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #1d39c4 0%, #409eff 100%);
}
.card {
  width: 400px;
  border-radius: 8px;
}
h2 {
  margin: 0 0 16px;
  text-align: center;
  font-size: 18px;
  font-weight: 600;
}
.foot {
  text-align: center;
  font-size: 14px;
}
.foot a {
  color: #409eff;
  text-decoration: none;
}
.foot a:hover {
  text-decoration: underline;
}
</style>
