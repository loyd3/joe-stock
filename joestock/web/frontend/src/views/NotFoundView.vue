<template>
  <!--
    NotFoundView - 404页面不存在视图
    用途：当用户访问不存在的页面时显示
    功能：
    - 显示404错误提示
    - 提供返回首页按钮
  -->
  <el-empty description="页面不存在">
    <el-button type="primary" @click="$router.push('/')">返回首页</el-button>
  </el-empty>
</template>

