<template>
  <div class="config-view">
    <el-card shadow="always" class="hero-card">
      <div class="hero-content">
        <div>
          <p class="hero-tagline">joestock · AI 配置管理</p>
          <h2>AI 分析功能配置</h2>
          <p class="hero-desc">
            管理 AI 分析功能的各项配置，包括 LLM 提供商、模型、API 密钥等设置。
          </p>
        </div>
        <el-space wrap>
          <el-statistic title="配置项" :value="configList.length" />
          <el-statistic title="分类数" :value="categories.length" />
        </el-space>
      </div>
    </el-card>

    <el-card shadow="hover">
      <template #header>
        <div class="section-header">
          <span>配置列表</span>
          <el-space>
            <el-select
              v-model="filterCategory"
              placeholder="选择分类"
              clearable
              style="width: 150px"
              @change="loadConfigList"
            >
              <el-option
                v-for="cat in categories"
                :key="cat"
                :label="cat"
                :value="cat"
              />
            </el-select>
            <el-select
              v-model="filterActive"
              placeholder="状态"
              clearable
              style="width: 120px"
              @change="loadConfigList"
            >
              <el-option label="启用" value="true" />
              <el-option label="禁用" value="false" />
            </el-select>
            <el-button type="primary" @click="handleAdd">
              <i class="fa fa-plus" /> 新增配置
            </el-button>
            <el-button type="primary" text @click="loadConfigList">
              <i class="fa fa-refresh" /> 刷新
            </el-button>
          </el-space>
        </div>
      </template>
      <el-table
        :data="configList"
        border
        height="500"
        v-loading="loading"
        empty-text="暂无配置"
      >
        <el-table-column prop="config_key" label="配置键" width="200" />
        <el-table-column prop="config_value" label="配置值" min-width="250">
          <template #default="{ row }">
            <span v-if="isSecretKey(row.config_key)" class="secret-value">
              {{ maskSecret(row.config_value) }}
            </span>
            <span v-else>{{ row.config_value }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="config_type" label="类型" width="100" />
        <el-table-column prop="category" label="分类" width="120" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="is_active" label="状态" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="160" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 配置编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="600px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="100px"
      >
        <el-form-item label="配置键" prop="config_key">
          <el-input
            v-model="formData.config_key"
            placeholder="请输入配置键"
            :disabled="!!formData.id"
          />
        </el-form-item>
        <el-form-item label="配置值" prop="config_value">
          <el-input
            v-model="formData.config_value"
            type="textarea"
            :rows="isSecretKey(formData.config_key) ? 2 : 4"
            placeholder="请输入配置值"
          />
        </el-form-item>
        <el-form-item label="配置类型" prop="config_type">
          <el-select v-model="formData.config_type" placeholder="选择类型">
            <el-option label="字符串" value="string" />
            <el-option label="数字" value="number" />
            <el-option label="布尔值" value="boolean" />
            <el-option label="JSON" value="json" />
          </el-select>
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="formData.category" placeholder="选择分类">
            <el-option
              v-for="cat in categories"
              :key="cat"
              :label="cat"
              :value="cat"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="2"
            placeholder="请输入描述"
          />
        </el-form-item>
        <el-form-item label="状态" prop="is_active">
          <el-switch v-model="formData.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref, nextTick } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import type { FormInstance, FormRules } from 'element-plus';
import {
  deleteAIConfig,
  fetchAIConfigCategories,
  fetchAIConfigList,
  saveAIConfig,
  type AIConfig
} from '@/api/modules/aiConfig';

const configList = ref<AIConfig[]>([]);
const categories = ref<string[]>([]);
const loading = ref(false);
const saving = ref(false);
const filterCategory = ref<string>('');
const filterActive = ref<string>('');

const dialogVisible = ref(false);
const dialogTitle = ref('新增配置');
const formRef = ref<FormInstance>();

const formData = reactive<AIConfig>({
  config_key: '',
  config_value: '',
  config_type: 'string',
  description: '',
  category: 'general',
  is_active: true
});

const formRules: FormRules = {
  config_key: [
    { required: true, message: '请输入配置键', trigger: 'blur' },
    { pattern: /^[a-zA-Z_][a-zA-Z0-9_]*$/, message: '配置键只能包含字母、数字和下划线，且不能以数字开头', trigger: 'blur' }
  ],
  config_value: [
    { required: true, message: '请输入配置值', trigger: 'blur' }
  ],
  config_type: [
    { required: true, message: '请选择配置类型', trigger: 'change' }
  ],
  category: [
    { required: true, message: '请选择分类', trigger: 'change' }
  ]
};

const isSecretKey = (key: string): boolean => {
  const secretPatterns = ['key', 'secret', 'token', 'password', 'api_key', 'apikey'];
  return secretPatterns.some(pattern => key.toLowerCase().includes(pattern));
};

const maskSecret = (value: string): string => {
  if (!value || value.length <= 8) return '****';
  return value.substring(0, 4) + '****' + value.substring(value.length - 4);
};

const loadConfigList = async () => {
  loading.value = true;
  try {
    const params: any = {};
    if (filterCategory.value) params.category = filterCategory.value;
    if (filterActive.value) params.is_active = filterActive.value === 'true';
    
    const res = await fetchAIConfigList(params);
    if (res.status === 'success') {
      configList.value = res.data || [];
    } else {
      ElMessage.error(res.message || '加载配置列表失败');
    }
  } catch (error) {
    ElMessage.error('无法获取配置列表');
  } finally {
    loading.value = false;
  }
};

const loadCategories = async (): Promise<void> => {
  try {
    const res = await fetchAIConfigCategories();
    if (res.status === 'success') {
      categories.value = res.data || [];
    }
  } catch (error) {
    console.error('加载分类失败', error);
  }
};

const handleAdd = () => {
  resetForm();
  dialogTitle.value = '新增配置';
  dialogVisible.value = true;
};

const handleEdit = async (row: AIConfig) => {
  // 确保分类列表已加载
  if (categories.value.length === 0) {
    await loadCategories();
  }
  
  // 设置表单数据
  setFormData(row);
};

const setFormData = (row: AIConfig) => {
  Object.assign(formData, {
    id: row.id,
    config_key: row.config_key || '',
    config_value: row.config_value || '',
    config_type: row.config_type || 'string',
    description: row.description || '',
    category: row.category || 'general',
    is_active: row.is_active !== undefined ? Boolean(row.is_active) : true
  });
  
  dialogTitle.value = '编辑配置';
  dialogVisible.value = true;
  
  // 确保表单验证状态重置
  nextTick(() => {
    formRef.value?.clearValidate();
  });
};

const handleDelete = async (row: AIConfig) => {
  if (!row.id) return;
  
  try {
    await ElMessageBox.confirm(
      `确定要删除配置「${row.config_key}」吗？`,
      '提示',
      { type: 'warning' }
    );
    
    const res = await deleteAIConfig(row.id);
    if (res.status === 'success') {
      ElMessage.success('删除成功');
      loadConfigList();
      loadCategories();
    } else {
      ElMessage.error(res.message || '删除失败');
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败');
    }
  }
};

const handleSave = async () => {
  if (!formRef.value) return;
  
  try {
    await formRef.value.validate();
    saving.value = true;
    
    const res = await saveAIConfig(formData);
    if (res.status === 'success') {
      ElMessage.success(res.message || '保存成功');
      dialogVisible.value = false;
      loadConfigList();
      loadCategories();
    } else {
      ElMessage.error(res.message || '保存失败');
    }
  } catch (error) {
    console.error('表单验证失败', error);
  } finally {
    saving.value = false;
  }
};

const resetForm = () => {
  Object.assign(formData, {
    id: undefined,
    config_key: '',
    config_value: '',
    config_type: 'string',
    description: '',
    category: 'general',
    is_active: true
  });
  formRef.value?.clearValidate();
};

onMounted(() => {
  loadConfigList();
  loadCategories();
});
</script>

<style scoped>
.config-view {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.hero-card {
  border-radius: 20px;
}

.hero-content {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  align-items: center;
}

.hero-tagline {
  letter-spacing: 0.2em;
  font-size: 0.85rem;
  text-transform: uppercase;
  color: #6366f1;
}

.hero-desc {
  color: #475467;
  line-height: 1.8;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
}

.secret-value {
  font-family: 'Courier New', monospace;
  color: #909399;
}
</style>

