<template>
  <div class="err">
    <h1>403</h1>
    <p>无权限访问</p>
    <el-button type="primary" @click="$router.push('/')">返回首页</el-button>
  </div>
</template>

<style scoped>
.err {
  padding: 48px;
  text-align: center;
}
</style>
