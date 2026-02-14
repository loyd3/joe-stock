<template>
  <!--
    AccountSettingsView - 账户设置视图

    用途：用户个人资料管理页面，展示和编辑用户个人信息
    功能：
    - 展示用户基本信息（用户名、邮箱、昵称、头像）
    - 编辑个人资料（邮箱、昵称、头像）
    - 修改密码（当前密码验证、新密码设置、密码强度检测）
    - 展示账户统计（收藏数量、AI分析次数、账户状态、最后登录时间）
    - 退出登录功能
  -->
  <div class="account-settings-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-user-circle banner-icon"></i>
          个人资料
        </h1>
        <p class="banner-subtitle">
          管理您的个人信息和账户设置
        </p>
      </div>
    </el-card>

    <!-- 用户信息概览 -->
    <el-card v-if="currentUser" shadow="hover" class="overview-card">
      <div class="user-overview">
        <div class="avatar-section">
          <el-avatar :size="80" :src="currentUser.avatar || ''" class="user-avatar">
            <i class="fa fa-user"></i>
          </el-avatar>
          <!-- <el-tag v-if="currentUser.is_admin" type="danger" size="small" class="admin-badge">
            <i class="fa fa-shield"></i> 管理员
          </el-tag> -->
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
      <el-row v-if="accountStats" :gutter="20" class="stats-row">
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

    <el-card v-if="currentUser" shadow="hover" class="settings-card">
      <template #header>
        <div class="card-header-with-action">
          <div class="card-header">
            <i class="fa fa-user"></i>
            <span>基本信息</span>
          </div>
          <div class="card-actions">
            <el-button 
              v-if="!isEditingProfile" 
              type="primary" 
              size="small"
              @click="startEditProfile"
            >
              <i class="fa fa-edit"></i> 编辑
            </el-button>
            <template v-else>
              <el-button 
                size="small"
                @click="cancelEditProfile"
              >
                <i class="fa fa-times"></i> 取消
              </el-button>
              <el-button 
                type="primary" 
                size="small"
                :loading="profileLoading"
                @click="updateProfile"
              >
                <i class="fa fa-save"></i> 保存
              </el-button>
            </template>
          </div>
        </div>
      </template>
      
      <!-- 查看模式 -->
      <div v-if="!isEditingProfile" class="profile-view-mode">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="用户名">
            {{ currentUser.username }}
          </el-descriptions-item>
          <el-descriptions-item label="邮箱">
            {{ currentUser.email || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="昵称">
            {{ currentUser.nickname || currentUser.username }}
          </el-descriptions-item>
          <el-descriptions-item label="头像">
            <div class="avatar-display">
              <el-avatar :size="60" :src="currentUser.avatar || ''" class="avatar-preview">
                <i class="fa fa-user"></i>
              </el-avatar>
              <span v-if="currentUser.avatar" class="avatar-url">{{ currentUser.avatar }}</span>
              <span v-else class="avatar-placeholder">未设置头像</span>
            </div>
          </el-descriptions-item>
        </el-descriptions>
      </div>
      
      <!-- 编辑模式 -->
      <div v-else>
        <el-form ref="profileFormRef" :model="profileForm" label-width="120px" :rules="profileRules">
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
              <el-button v-if="profileForm.email" type="text" @click="generateGravatarUrl">
                <i class="fa fa-image"></i> 关于Gravatar
              </el-button>
            </div>
          </el-form-item>
        </el-form>
        
        <!-- 修改密码部分（仅在编辑模式下显示） -->
        <el-divider>
          <i class="fa fa-lock"></i> 修改密码
        </el-divider>
        
        <el-form ref="passwordFormRef" :model="passwordForm" label-width="120px" :rules="passwordRules">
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
              <div v-if="passwordForm.new_password" class="password-strength">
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
            <el-button type="primary" :loading="passwordLoading" @click="changePassword">
              <i class="fa fa-key"></i> 修改密码
            </el-button>
          </el-form-item>
        </el-form>
      </div>
    </el-card>

    <!-- 未登录时显示提示 -->
    <el-card v-if="!currentUser" shadow="hover" class="settings-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-info-circle"></i>
          <span>提示</span>
        </div>
      </template>
      <div class="login-prompt">
        <p>您尚未登录，请先登录以访问账户设置功能。</p>
        <el-button type="primary" size="large" @click="goToLogin">
          <i class="fa fa-sign-in"></i> 前往登录
        </el-button>
      </div>
    </el-card>

    <el-card v-if="currentUser" shadow="hover" class="settings-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-cog"></i>
          <span>账户操作</span>
        </div>
      </template>
      
      <el-button type="danger" :loading="logoutLoading" @click="handleLogout">
        <i class="fa fa-sign-out"></i> 退出登录
      </el-button>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * AccountSettingsView 账户设置视图组件
 *
 * 功能说明：
 * 本组件是用户个人资料管理页面，提供用户信息的查看和编辑功能。
 *
 * 核心功能：
 * 1. 用户信息展示：
 *    - 展示用户头像、用户名、邮箱、昵称
 *    - 展示账户统计（收藏数量、AI分析次数、账户状态、最后登录时间）
 *
 * 2. 个人资料编辑：
 *    - 编辑邮箱、昵称、头像URL
 *    - 支持Gravatar头像
 *    - 表单验证
 *
 * 3. 密码修改：
 *    - 验证当前密码
 *    - 设置新密码（密码强度检测）
 *    - 确认密码验证
 *
 * 4. 账户操作：
 *    - 退出登录
 *
 * 数据流向：
 * 1. 组件挂载时加载用户信息和账户统计
 * 2. 用户编辑资料后提交到后端API
 * 3. 修改密码需要验证当前密码
 * 4. 退出登录清除用户状态
 *
 * 依赖API：
 * - getCurrentUser: 获取当前用户信息
 * - updateProfile: 更新用户资料
 * - changePassword: 修改密码
 * - getAccountStats: 获取账户统计
 * - logout: 用户登出
 */

import { ref, reactive, onMounted, computed } from 'vue';
import { ElMessage, ElMessageBox, FormInstance, FormRules } from 'element-plus';
import { updateProfile as updateUserProfile, changePassword as changeUserPassword, getAccountStats, type AccountStats } from '@/api/modules/account';
import { useRouter, useRoute } from 'vue-router';
import { useUserStore } from '@/stores/user';

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

const currentUser = computed(() => userStore.user);
const accountStats = ref<AccountStats | null>(null);
const profileLoading = ref(false);
const passwordLoading = ref(false);
const logoutLoading = ref(false);
const statsLoading = ref(false);
const isEditingProfile = ref(false);

const profileFormRef = ref<FormInstance>();
const passwordFormRef = ref<FormInstance>();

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
    await userStore.loadUser();
    if (userStore.user) {
      profileForm.email = userStore.user.email || '';
      profileForm.nickname = userStore.user.nickname || '';
      profileForm.avatar = userStore.user.avatar || '';
      await loadAccountStats();
    }
  } catch (error: any) {
    console.error('加载用户信息失败:', error);
    accountStats.value = null;
  }
};

// 保存原始数据，用于取消编辑时恢复
const originalProfileData = reactive({
  email: '',
  nickname: '',
  avatar: ''
});

const startEditProfile = () => {
  // 保存当前数据作为原始数据
  originalProfileData.email = profileForm.email;
  originalProfileData.nickname = profileForm.nickname;
  originalProfileData.avatar = profileForm.avatar;
  isEditingProfile.value = true;
};

const cancelEditProfile = () => {
  // 恢复原始数据
  profileForm.email = originalProfileData.email;
  profileForm.nickname = originalProfileData.nickname;
  profileForm.avatar = originalProfileData.avatar;
  // 清除密码表单
  passwordForm.old_password = '';
  passwordForm.new_password = '';
  passwordForm.confirm_password = '';
  passwordStrength.percentage = 0;
  passwordStrength.status = 'exception';
  passwordStrength.text = '弱';
  isEditingProfile.value = false;
  // 清除表单验证状态
  if (profileFormRef.value) {
    profileFormRef.value.clearValidate();
  }
  if (passwordFormRef.value) {
    passwordFormRef.value.clearValidate();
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

const goToLogin = () => {
  router.push({
    path: '/login',
    query: { redirect: router.currentRoute.value.fullPath }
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
        // 更新成功后退出编辑模式
        isEditingProfile.value = false;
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
        // 清除密码表单
        passwordForm.old_password = '';
        passwordForm.new_password = '';
        passwordForm.confirm_password = '';
        passwordStrength.percentage = 0;
        passwordStrength.status = 'exception';
        passwordStrength.text = '弱';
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
        await userStore.logout();
        accountStats.value = null;
        ElMessage.success('已退出登录');
        // 跳转到登录页面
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
/**
 * AccountSettingsView 样式
 *
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为渐变色标题横幅（hero-banner）
 * - 用户信息概览卡片（overview-card）
 * - 基本信息编辑卡片（settings-card）
 * - 账户操作卡片
 * - 支持响应式设计
 *
 * 样式分类：
 * 1. 布局样式：页面整体结构和间距
 * 2. 横幅样式：标题区域的渐变背景和文字样式
 * 3. 用户信息样式：头像、用户名、元信息展示
 * 4. 统计卡片样式：账户统计数据的展示
 * 5. 表单样式：编辑模式下的表单布局
 * 6. 密码强度样式：密码强度指示器
 * 7. 响应式样式：移动端适配
 */

.account-settings-view {
  padding: 20px;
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
  color:#fff;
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

.card-header-with-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.profile-view-mode {
  padding: 8px 0;
}

.avatar-display {
  display: flex;
  align-items: center;
  gap: 12px;
}

.avatar-url {
  font-size: 0.9rem;
  color: #606266;
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.avatar-placeholder {
  font-size: 0.9rem;
  color: #909399;
  font-style: italic;
}

/* 编辑模式下的分隔线样式 */
:deep(.el-divider__text) {
  background-color: #fff;
  padding: 0 16px;
  color: #606266;
  font-weight: 600;
  font-size: 0.95rem;
}

:deep(.el-divider__text i) {
  margin-right: 6px;
  color: #409eff;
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
  /* font-size: 2rem; */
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

.login-prompt {
  text-align: center;
  padding: 40px 20px;
}

.login-prompt p {
  font-size: 1.1rem;
  color: #606266;
  margin-bottom: 24px;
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

