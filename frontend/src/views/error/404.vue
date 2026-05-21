<template>
  <div class="err">
    <h1>404</h1>
    <p>页面不存在</p>
    <el-button type="primary" @click="$router.push('/')">返回首页</el-button>
  </div>
</template>

<style scoped>
.err {
  padding: 48px;
  text-align: center;
}
</style>
