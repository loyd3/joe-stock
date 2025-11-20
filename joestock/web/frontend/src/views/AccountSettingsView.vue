<template>
  <div class="account-settings-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-user-circle banner-icon"></i>
          账户设置
        </h1>
        <p class="banner-subtitle">
          管理您的账户信息和个人设置
        </p>
      </div>
    </el-card>

    <!-- 用户信息概览 -->
    <el-card shadow="hover" class="overview-card" v-if="currentUser">
      <div class="user-overview">
        <div class="avatar-section">
          <el-avatar :size="80" :src="currentUser.avatar || ''" class="user-avatar">
            <i class="fa fa-user"></i>
          </el-avatar>
          <el-tag v-if="currentUser.is_admin" type="danger" size="small" class="admin-badge">
            <i class="fa fa-shield"></i> 管理员
          </el-tag>
        </div>
        <div class="user-info">
          <h2 class="username">{{ currentUser.nickname || currentUser.username }}</h2>
          <p class="user-meta">
            <span><i class="fa fa-user"></i> {{ currentUser.username }}</span>
            <span v-if="currentUser.email"><i class="fa fa-envelope"></i> {{ currentUser.email }}</span>
            <span v-if="accountStats?.created_at">
              <i class="fa fa-calendar"></i> 注册于 {{ formatDate(accountStats.created_at) }}
            </span>
          </p>
        </div>
      </div>
      
      <!-- 账户统计 -->
      <el-row :gutter="20" class="stats-row" v-if="accountStats">
        <el-col :xs="12" :sm="12" :md="6">
          <div class="stat-item">
            <div class="stat-value">{{ accountStats.favorites_count || 0 }}</div>
            <div class="stat-label">
              <i class="fa fa-star"></i> 收藏股票
            </div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <div class="stat-item">
            <div class="stat-value">{{ accountStats.ai_analysis_count || 0 }}</div>
            <div class="stat-label">
              <i class="fa fa-magic"></i> AI分析
            </div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <div class="stat-item">
            <div class="stat-value">
              <i class="fa fa-check-circle"></i>
            </div>
            <div class="stat-label">账户状态</div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="12" :md="6">
          <div class="stat-item">
            <div class="stat-value">
              {{ accountStats?.last_login_at ? formatDate(accountStats.last_login_at) : '从未登录' }}
            </div>
            <div class="stat-label">最后登录</div>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <el-card shadow="hover" class="settings-card" v-if="currentUser">
      <template #header>
        <div class="card-header">
          <i class="fa fa-user"></i>
          <span>个人信息</span>
        </div>
      </template>
      
      <el-form :model="profileForm" label-width="120px" :rules="profileRules" ref="profileFormRef">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="currentUser.username" disabled />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="profileForm.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="profileForm.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item label="头像" prop="avatar">
          <div class="avatar-upload-section">
            <el-avatar :size="60" :src="profileForm.avatar || ''" class="avatar-preview">
              <i class="fa fa-user"></i>
            </el-avatar>
            <el-input 
              v-model="profileForm.avatar" 
              placeholder="头像URL（可选）" 
              class="avatar-input"
            />
            <el-button type="text" @click="generateGravatarUrl" v-if="profileForm.email">
              <i class="fa fa-image"></i> 关于Gravatar
            </el-button>
          </div>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="updateProfile" :loading="profileLoading">
            <i class="fa fa-save"></i> 保存修改
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="hover" class="settings-card" v-if="currentUser">
      <template #header>
        <div class="card-header">
          <i class="fa fa-lock"></i>
          <span>修改密码</span>
        </div>
      </template>
      
      <el-form :model="passwordForm" label-width="120px" :rules="passwordRules" ref="passwordFormRef">
        <el-form-item label="当前密码" prop="old_password">
          <el-input v-model="passwordForm.old_password" type="password" placeholder="请输入当前密码" show-password />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <div class="password-input-wrapper">
            <el-input 
              v-model="passwordForm.new_password" 
              type="password" 
              placeholder="请输入新密码（至少6个字符）" 
              show-password 
              @input="checkPasswordStrength"
            />
            <div class="password-strength" v-if="passwordForm.new_password">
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
          </div>
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input v-model="passwordForm.confirm_password" type="password" placeholder="请再次输入新密码" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="changePassword" :loading="passwordLoading">
            <i class="fa fa-key"></i> 修改密码
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="hover" class="settings-card" v-if="!currentUser">
      <template #header>
        <div class="card-header">
          <i class="fa fa-sign-in"></i>
          <span>登录</span>
        </div>
      </template>
      
      <el-form :model="loginForm" label-width="120px" :rules="loginRules" ref="loginFormRef">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="loginForm.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="loginForm.password" type="password" placeholder="请输入密码" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleLogin" :loading="loginLoading" style="width: 100%;">
            <i class="fa fa-sign-in"></i> 登录
          </el-button>
        </el-form-item>
        <el-form-item>
          <el-button type="text" @click="showRegister = true" style="width: 100%; text-align: center;">
            还没有账户？立即注册
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="hover" class="settings-card" v-if="!currentUser && showRegister">
      <template #header>
        <div class="card-header">
          <i class="fa fa-user-plus"></i>
          <span>注册</span>
        </div>
      </template>
      
      <el-form :model="registerForm" label-width="120px" :rules="registerRules" ref="registerFormRef">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="registerForm.username" placeholder="请输入用户名（3-50个字符）" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="registerForm.password" type="password" placeholder="请输入密码（至少6个字符）" show-password />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input v-model="registerForm.confirm_password" type="password" placeholder="请再次输入密码" show-password />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="registerForm.email" placeholder="请输入邮箱（可选）" />
        </el-form-item>
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="registerForm.nickname" placeholder="请输入昵称（可选）" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleRegister" :loading="registerLoading" style="width: 100%;">
            <i class="fa fa-user-plus"></i> 注册
          </el-button>
        </el-form-item>
        <el-form-item>
          <el-button type="text" @click="showRegister = false" style="width: 100%; text-align: center;">
            已有账户？立即登录
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="hover" class="settings-card" v-if="currentUser">
      <template #header>
        <div class="card-header">
          <i class="fa fa-sign-out"></i>
          <span>账户操作</span>
        </div>
      </template>
      
      <el-button type="danger" @click="handleLogout" :loading="logoutLoading" style="width: 100%;">
        <i class="fa fa-sign-out"></i> 退出登录
      </el-button>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue';
import { ElMessage, ElMessageBox, FormInstance, FormRules } from 'element-plus';
import { getCurrentUser, login, logout, register, updateProfile as updateUserProfile, changePassword as changeUserPassword, getAccountStats, type UserAccount, type AccountStats } from '@/api/modules/account';
import { useRouter } from 'vue-router';

const router = useRouter();
const currentUser = ref<UserAccount | null>(null);
const accountStats = ref<AccountStats | null>(null);
const showRegister = ref(false);
const loginLoading = ref(false);
const registerLoading = ref(false);
const profileLoading = ref(false);
const passwordLoading = ref(false);
const logoutLoading = ref(false);
const statsLoading = ref(false);

const loginFormRef = ref<FormInstance>();
const registerFormRef = ref<FormInstance>();
const profileFormRef = ref<FormInstance>();
const passwordFormRef = ref<FormInstance>();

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

const profileForm = reactive({
  email: '',
  nickname: '',
  avatar: ''
});

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
});

const passwordStrength = reactive({
  percentage: 0,
  status: 'exception' as 'success' | 'exception' | 'warning',
  text: '弱'
});

const validateConfirmPassword = (rule: any, value: any, callback: any) => {
  if (value !== passwordForm.new_password) {
    callback(new Error('两次输入的密码不一致'));
  } else {
    callback();
  }
};

const validateRegisterConfirmPassword = (rule: any, value: any, callback: any) => {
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
    { validator: validateRegisterConfirmPassword, trigger: 'blur' }
  ],
  email: [
    { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
  ]
};

const profileRules: FormRules = {
  email: [
    { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
  ]
};

const passwordRules: FormRules = {
  old_password: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6个字符', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
};

const loadCurrentUser = async () => {
  try {
    const user = await getCurrentUser();
    currentUser.value = user;
    profileForm.email = user.email || '';
    profileForm.nickname = user.nickname || '';
    profileForm.avatar = user.avatar || '';
    await loadAccountStats();
  } catch (error: any) {
    if (error.response?.status !== 401) {
      console.error('获取用户信息失败:', error);
    }
    currentUser.value = null;
    accountStats.value = null;
  }
};

const loadAccountStats = async () => {
  if (!currentUser.value) return;
  
  statsLoading.value = true;
  try {
    const stats = await getAccountStats();
    accountStats.value = stats;
  } catch (error: any) {
    console.error('获取账户统计失败:', error);
  } finally {
    statsLoading.value = false;
  }
};

const generateGravatarUrl = () => {
  if (profileForm.email) {
    // 提示用户Gravatar需要MD5哈希，建议使用在线工具或后端生成
    ElMessageBox.alert(
      'Gravatar头像需要邮箱的MD5哈希值。您可以使用以下方式：\n\n1. 访问 https://en.gravatar.com/ 注册并上传头像\n2. 或使用在线MD5工具生成哈希值后手动输入头像URL\n3. 或直接输入其他头像URL',
      'Gravatar头像',
      {
        confirmButtonText: '我知道了',
        type: 'info'
      }
    );
  } else {
    ElMessage.warning('请先填写邮箱地址');
  }
};

const checkPasswordStrength = () => {
  const password = passwordForm.new_password;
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

const formatDate = (dateString: string): string => {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  });
};

const handleLogin = async () => {
  if (!loginFormRef.value) return;
  
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loginLoading.value = true;
      try {
        const user = await login(loginForm);
        currentUser.value = user;
        ElMessage.success('登录成功');
        await loadCurrentUser();
      } catch (error: any) {
        ElMessage.error(error.response?.data?.message || '登录失败');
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
        await register({
          username: registerForm.username,
          password: registerForm.password,
          email: registerForm.email || undefined,
          nickname: registerForm.nickname || undefined
        });
        ElMessage.success('注册成功，已自动登录');
        await loadCurrentUser();
        showRegister.value = false;
      } catch (error: any) {
        ElMessage.error(error.response?.data?.message || '注册失败');
      } finally {
        registerLoading.value = false;
      }
    }
  });
};

const updateProfile = async () => {
  if (!profileFormRef.value) return;
  
  await profileFormRef.value.validate(async (valid) => {
    if (valid) {
      profileLoading.value = true;
      try {
        await updateUserProfile({
          email: profileForm.email || undefined,
          nickname: profileForm.nickname || undefined,
          avatar: profileForm.avatar || undefined
        });
        ElMessage.success('更新成功');
        await loadCurrentUser();
      } catch (error: any) {
        ElMessage.error(error.response?.data?.message || '更新失败');
      } finally {
        profileLoading.value = false;
      }
    }
  });
};

const changePassword = async () => {
  if (!passwordFormRef.value) return;
  
  await passwordFormRef.value.validate(async (valid) => {
    if (valid) {
      passwordLoading.value = true;
      try {
        await changeUserPassword({
          old_password: passwordForm.old_password,
          new_password: passwordForm.new_password
        });
        ElMessage.success('密码修改成功');
        passwordForm.old_password = '';
        passwordForm.new_password = '';
        passwordForm.confirm_password = '';
        if (passwordFormRef.value) {
          passwordFormRef.value.resetFields();
        }
      } catch (error: any) {
        ElMessage.error(error.response?.data?.message || '修改密码失败');
      } finally {
        passwordLoading.value = false;
      }
    }
  });
};

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    logoutLoading.value = true;
      try {
        await logout();
        currentUser.value = null;
        accountStats.value = null;
        ElMessage.success('已退出登录');
        // 刷新页面以清除所有状态
        router.push('/user/account-settings');
      } catch (error: any) {
        ElMessage.error('退出登录失败');
      } finally {
        logoutLoading.value = false;
      }
  } catch {
    // 用户取消
  }
};

onMounted(() => {
  loadCurrentUser();
});
</script>

<style scoped>
.account-settings-view {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.hero-banner {
  margin-bottom: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
}

.hero-content {
  text-align: center;
  color: white;
  padding: 40px 20px;
}

.banner-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

.settings-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 1.1rem;
}

.card-header i {
  color: #409eff;
  font-size: 1.2rem;
}

/* 用户信息概览 */
.overview-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.user-overview {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 20px 0;
  border-bottom: 1px solid #ebeef5;
  margin-bottom: 20px;
}

.avatar-section {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.user-avatar {
  border: 3px solid #409eff;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
}

.admin-badge {
  margin-top: 4px;
}

.user-info {
  flex: 1;
}

.username {
  font-size: 1.5rem;
  font-weight: 600;
  margin: 0 0 12px 0;
  color: #303133;
}

.user-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin: 0;
  color: #606266;
  font-size: 0.9rem;
}

.user-meta span {
  display: flex;
  align-items: center;
  gap: 6px;
}

.user-meta i {
  color: #909399;
}

/* 统计卡片 */
.stats-row {
  margin-top: 20px;
}

.stat-item {
  text-align: center;
  padding: 16px;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  border-radius: 8px;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.stat-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
}

.stat-value {
  font-size: 2rem;
  font-weight: 700;
  color: #409eff;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 0.9rem;
  color: #606266;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.stat-label i {
  color: #909399;
}

/* 头像上传区域 */
.avatar-upload-section {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.avatar-preview {
  border: 2px solid #dcdfe6;
  border-radius: 50%;
}

.avatar-input {
  flex: 1;
  min-width: 200px;
}

/* 密码强度指示器 */
.password-input-wrapper {
  width: 100%;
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

/* 响应式设计 */
@media (max-width: 768px) {
  .user-overview {
    flex-direction: column;
    text-align: center;
  }
  
  .user-meta {
    justify-content: center;
  }
  
  .stat-item {
    margin-bottom: 12px;
  }
  
  .avatar-upload-section {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .avatar-input {
    width: 100%;
  }
}
</style>

