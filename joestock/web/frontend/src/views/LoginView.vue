<template>
  <!--
    LoginView - 登录视图
    用途：用户登录和注册页面
    功能：
    - 用户登录（用户名、密码）
    - 用户注册（用户名、密码、确认密码）
    - 登录状态验证
    - 登录成功后跳转到首页
  -->
  <div class="login-view">
    <!-- 初始化加载状态：验证登录状态 -->
    <div v-if="initializing" class="initializing-overlay">
      <el-card shadow="always" class="loading-card">
        <div class="loading-content">
          <el-icon class="is-loading" :size="40">
            <Loading />
          </el-icon>
          <p>正在验证登录状态...</p>
        </div>
      </el-card>
    </div>
    
    <!-- 登录/注册表单 -->
    <div v-else class="login-container">
      <el-card shadow="always" class="login-card">
        <template #header>
          <div class="card-header">
            <h1 class="login-title">
              <i class="fa fa-line-chart"></i>
              joestock
            </h1>
            <p class="login-subtitle">股票分析系统</p>
          </div>
        </template>

        <!-- 登录表单 -->
        <el-form
          v-if="!showRegister"
          ref="loginFormRef"
          :model="loginForm"
          :rules="loginRules"
          label-width="0"
          class="login-form"
        >
          <el-form-item prop="username">
            <el-input
              v-model="loginForm.username"
              placeholder="请输入用户名"
              size="large"
              @keyup.enter="handleLogin"
            >
              <template #prefix>
                <i class="fa fa-user"></i>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item prop="password">
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="请输入密码"
              size="large"
              show-password
              @keyup.enter="handleLogin"
            >
              <template #prefix>
                <i class="fa fa-lock"></i>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="loginLoading"
              class="login-button"
              @click="handleLogin"
            >
              登录
            </el-button>
          </el-form-item>
          <el-form-item>
            <el-button
              type="text"
              class="register-link"
              @click="showRegister = true"
            >
              还没有账户？立即注册
            </el-button>
          </el-form-item>
        </el-form>

        <!-- 注册表单 -->
        <el-form
          v-else
          ref="registerFormRef"
          :model="registerForm"
          :rules="registerRules"
          label-width="0"
          class="login-form"
        >
          <el-form-item prop="username">
            <el-input
              v-model="registerForm.username"
              placeholder="请输入用户名（3-50个字符）"
              size="large"
            >
              <template #prefix>
                <i class="fa fa-user"></i>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item prop="password">
            <el-input
              v-model="registerForm.password"
              type="password"
              placeholder="请输入密码（至少6个字符）"
              size="large"
              show-password
              @input="checkPasswordStrength"
            >
              <template #prefix>
                <i class="fa fa-lock"></i>
              </template>
            </el-input>
            <div v-if="registerForm.password" class="password-strength">
              <div class="strength-label">密码强度：</div>
              <el-progress
                :percentage="passwordStrength.percentage"
                :status="passwordStrength.status"
                :stroke-width="6"
                :show-text="false"
              />
              <span class="strength-text" :class="passwordStrength.status">
                {{ passwordStrength.text }}
              </span>
            </div>
          </el-form-item>
          <el-form-item prop="confirm_password">
            <el-input
              v-model="registerForm.confirm_password"
              type="password"
              placeholder="请再次输入密码"
              size="large"
              show-password
              @keyup.enter="handleRegister"
            >
              <template #prefix>
                <i class="fa fa-lock"></i>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item prop="email">
            <el-input
              v-model="registerForm.email"
              placeholder="请输入邮箱（可选）"
              size="large"
            >
              <template #prefix>
                <i class="fa fa-envelope"></i>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item prop="nickname">
            <el-input
              v-model="registerForm.nickname"
              placeholder="请输入昵称（可选）"
              size="large"
            >
              <template #prefix>
                <i class="fa fa-smile-o"></i>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="registerLoading"
              class="login-button"
              @click="handleRegister"
            >
              <i class="fa fa-user-plus"></i> 注册
            </el-button>
          </el-form-item>
          <el-form-item>
            <el-button
              type="text"
              class="register-link"
              @click="showRegister = false"
            >
              已有账户？立即登录
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * LoginView 登录视图组件
 * 
 * 功能说明：
 * 本组件用于用户登录和注册，验证用户身份。
 * 
 * 核心功能：
 * 1. 登录功能：
 *    - 用户名和密码验证
 *    - 表单验证
 *    - 登录成功后保存Token
 * 
 * 2. 注册功能：
 *    - 用户名、密码、确认密码验证
 *    - 密码强度检查
 *    - 注册成功后自动登录
 * 
 * 3. 状态验证：
 *    - 组件挂载时验证登录状态
 *    - 已登录用户自动跳转到首页
 * 
 * 数据流向：
 * 1. 用户输入登录/注册信息
 * 2. 提交到后端API验证
 * 3. 成功后保存Token到Cookie
 * 4. 跳转到首页
 * 
 * 依赖API：
 * - login: 用户登录
 * - register: 用户注册
 * - getCurrentUser: 获取当前用户信息
 */

import { ref, reactive, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { ElMessage } from 'element-plus';
import type { FormInstance, FormRules } from 'element-plus';
import { useUserStore } from '@/stores/user';
import { Loading } from '@element-plus/icons-vue';
import { login, register } from '@/api/modules/account';

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

const showRegister = ref(false);
const loginLoading = ref(false);
const registerLoading = ref(false);
const initializing = ref(true); // 初始化状态

const loginFormRef = ref<FormInstance>();
const registerFormRef = ref<FormInstance>();

const loginForm = reactive({
  username: '',
  password: ''
});

const registerForm = reactive({
  username: '',
  password: '',
  confirm_password: '',
  email: '',
  nickname: ''
});

const passwordStrength = reactive({
  percentage: 0,
  status: 'exception' as 'success' | 'exception' | 'warning',
  text: '弱'
});

const validateConfirmPassword = (rule: any, value: any, callback: any) => {
  if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'));
  } else {
    callback();
  }
};

const loginRules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
};

const registerRules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度在3到50个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6个字符', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ],
  email: [
    { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
  ]
};

const checkPasswordStrength = () => {
  const password = registerForm.password;
  if (!password) {
    passwordStrength.percentage = 0;
    passwordStrength.status = 'exception';
    passwordStrength.text = '弱';
    return;
  }
  
  let strength = 0;
  let status: 'success' | 'exception' | 'warning' = 'exception';
  let text = '弱';
  
  // 长度检查
  if (password.length >= 6) strength += 20;
  if (password.length >= 8) strength += 10;
  if (password.length >= 12) strength += 10;
  
  // 字符类型检查
  if (/[a-z]/.test(password)) strength += 15;
  if (/[A-Z]/.test(password)) strength += 15;
  if (/[0-9]/.test(password)) strength += 15;
  if (/[^a-zA-Z0-9]/.test(password)) strength += 15;
  
  // 确定状态和文本
  if (strength >= 80) {
    status = 'success';
    text = '强';
  } else if (strength >= 50) {
    status = 'warning';
    text = '中';
  } else {
    status = 'exception';
    text = '弱';
  }
  
  passwordStrength.percentage = strength;
  passwordStrength.status = status;
  passwordStrength.text = text;
};

const handleLogin = async () => {
  if (!loginFormRef.value) return;
  
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loginLoading.value = true;
      try {
        const user = await login(loginForm);
        const token = userStore.getTokenFromCookie();
        if (token) {
          await userStore.setUser(user, token);
        }
        ElMessage.success({
          message: '登录成功',
          type: 'success',
          duration: 1500
        });
        
        // 短暂延迟后跳转，让用户看到成功提示
        setTimeout(() => {
          // 如果有重定向参数，跳转到目标页面
          const redirect = route.query.redirect as string;
          if (redirect && redirect !== '/login') {
            router.replace(redirect);
          } else {
            router.replace('/dashboard');
          }
        }, 500);
      } catch (error: any) {
        const errorMessage = error.response?.data?.message || error.message || '登录失败，请检查用户名和密码';
        ElMessage.error({
          message: errorMessage,
          duration: 3000
        });
      } finally {
        loginLoading.value = false;
      }
    }
  });
};

const handleRegister = async () => {
  if (!registerFormRef.value) return;
  
  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      registerLoading.value = true;
      try {
        const response = await register({
          username: registerForm.username,
          password: registerForm.password,
          email: registerForm.email || undefined,
          nickname: registerForm.nickname || undefined
        });
        
        // 注册成功后自动登录
        const token = userStore.getTokenFromCookie();
        if (response.data && token) {
          await userStore.setUser(response.data, token);
        }
        
        ElMessage.success({
          message: '注册成功，已自动登录',
          type: 'success',
          duration: 1500
        });
        
        // 短暂延迟后跳转，让用户看到成功提示
        setTimeout(() => {
          router.replace('/dashboard');
        }, 500);
      } catch (error: any) {
        const errorMessage = error.response?.data?.message || error.message || '注册失败，请检查输入信息';
        ElMessage.error({
          message: errorMessage,
          duration: 3000
        });
      } finally {
        registerLoading.value = false;
      }
    }
  });
};

onMounted(async () => {
  // 如果用户状态未初始化，先加载
  if (!userStore.initialized && !userStore.loading) {
    await userStore.loadUser();
  }
  
  // 等待初始化完成
  if (userStore.loading) {
    // 等待加载完成
    const checkInitialized = setInterval(() => {
      if (!userStore.loading && userStore.initialized) {
        clearInterval(checkInitialized);
        handleInitialCheck();
      }
    }, 100);
    
    // 超时保护（5秒）
    setTimeout(() => {
      clearInterval(checkInitialized);
      if (userStore.initialized) {
        handleInitialCheck();
      } else {
        initializing.value = false;
      }
    }, 5000);
  } else {
    handleInitialCheck();
  }
});

const handleInitialCheck = () => {
  initializing.value = false;
  
  // 如果已经登录，跳转到首页或重定向页面
  if (userStore.isAuthenticated) {
    const redirect = route.query.redirect as string;
    router.replace(redirect || '/dashboard');
  }
};
</script>

<style scoped>
.login-view {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100vw;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 0;
  margin: 0;
  overflow: auto;
  z-index: 9999;
}

.login-container {
  width: 100%;
  max-width: 450px;
}

.login-card {
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.card-header {
  text-align: center;
  padding: 20px 0;
}

.login-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin: 0 0 8px 0;
  color: #303133;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.login-title i {
  color: #409eff;
}

.login-subtitle {
  font-size: 1rem;
  color: #909399;
  margin: 0;
}

.login-form {
  padding: 20px 0;
}

.login-button {
  width: 100%;
  height: 44px;
  font-size: 16px;
  font-weight: 500;
}

.register-link {
  width: 100%;
  text-align: center;
  color: #409eff;
  font-size: 14px;
}

.register-link:hover {
  color: #66b1ff;
}

.password-strength {
  margin-top: 8px;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.strength-label {
  font-size: 0.85rem;
  color: #606266;
}

.password-strength :deep(.el-progress) {
  flex: 1;
  min-width: 100px;
  max-width: 200px;
}

.strength-text {
  font-size: 0.85rem;
  font-weight: 500;
}

.strength-text.success {
  color: #67c23a;
}

.strength-text.warning {
  color: #e6a23c;
}

.strength-text.exception {
  color: #f56c6c;
}

/* 初始化加载状态 */
.initializing-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100vw;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 0;
  margin: 0;
  z-index: 9999;
}

.loading-card {
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  min-width: 300px;
}

.loading-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  gap: 20px;
}

.loading-content p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .login-container {
    max-width: 100%;
    padding: 20px;
  }
  
  .login-title {
    font-size: 2rem;
  }
  
  .login-card {
    border-radius: 0;
    box-shadow: none;
  }
}
</style>

