<template>
  <!--
    AIConfigView - AI配置管理视图

    用途：管理AI分析功能的各项配置，包括LLM提供商、模型、API密钥等设置
    功能：
    - 配置列表展示（配置键、值、类型、分类、描述、状态）
    - 配置筛选（按分类、状态筛选）
    - 新增/编辑配置
    - 删除配置
    - 配置模板应用（LLM提供商模板、数据源配置模板）
    - 敏感信息掩码显示（API密钥等）
  -->
  <div class="config-view">
    <PermissionGuard permission="config:view">
    <!-- 顶部横幅：页面标题和统计信息 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-cog banner-icon"></i>
          AI 配置管理
        </h1>
        <p class="banner-subtitle">
          管理 AI 分析功能的各项配置，包括 LLM 提供商、模型、API 密钥等设置
        </p>
        <div class="banner-stats">
          <el-space wrap>
            <el-statistic title="配置项" :value="configList.length" />
            <el-statistic title="分类数" :value="categories.length" />
          </el-space>
        </div>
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
              <el-button type="success" @click="showTemplateDialog = true">
                <i class="fa fa-magic" /> 使用模板
              </el-button>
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
        v-loading="loading"
        :data="configList"
        border
        height="500"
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
      :modal-append-to-body="true"
      :append-to-body="true"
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

    <!-- 模板选择对话框 -->
    <el-dialog
      v-model="showTemplateDialog"
      title="选择配置模板"
      width="900px"
      class="template-dialog"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <el-tabs v-model="templateTab" class="template-tabs">
        <el-tab-pane label="LLM 提供商" name="llm">
          <div class="template-list">
            <el-card
              v-for="template in llmTemplates"
              :key="template.id"
              shadow="hover"
              class="template-card"
              :class="{ 'template-selected': selectedTemplate?.id === template.id }"
              @click="selectedTemplate = template"
            >
          <div class="template-header">
            <div class="template-icon">
              <i :class="template.icon"></i>
            </div>
            <div class="template-info">
              <h3>{{ template.name }}</h3>
              <p>{{ template.description }}</p>
            </div>
            <el-radio 
              :model-value="selectedTemplate?.id === template.id" 
              @change="selectedTemplate = template" 
            />
          </div>
          <el-divider />
          <div class="template-configs">
            <div 
              v-for="config in template.configs" 
              :key="config.key" 
              class="config-item"
              :class="{ 'config-secret': config.isSecret }"
            >
              <div class="config-left">
                <span class="config-key">{{ config.key }}</span>
                <span class="config-desc">{{ config.description }}</span>
              </div>
              <div class="config-right">
                <el-tag v-if="config.value && !config.isSecret" type="success" size="small">
                  {{ config.value }}
                </el-tag>
                <el-tag v-else-if="config.isSecret && config.value" type="warning" size="small">
                  <i class="fa fa-lock"></i> 已设置
                </el-tag>
                <el-tag v-else type="info" size="small">
                  <i class="fa fa-edit"></i> 需填写
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>
      </div>
        </el-tab-pane>
        
        <el-tab-pane label="数据源配置" name="data_source">
          <div class="template-list">
            <el-card
              v-for="template in dataSourceTemplates"
              :key="template.id"
              shadow="hover"
              class="template-card"
              :class="{ 'template-selected': selectedTemplate?.id === template.id }"
              @click="selectedTemplate = template"
            >
              <div class="template-header">
                <div class="template-icon">
                  <i :class="template.icon"></i>
                </div>
                <div class="template-info">
                  <h3>{{ template.name }}</h3>
                  <p>{{ template.description }}</p>
                </div>
                <el-radio 
                  :model-value="selectedTemplate?.id === template.id" 
                  @change="selectedTemplate = template" 
                />
              </div>
              <el-divider />
              <div class="template-configs">
                <div 
                  v-for="config in template.configs" 
                  :key="config.key" 
                  class="config-item"
                  :class="{ 'config-secret': config.isSecret }"
                >
                  <div class="config-left">
                    <span class="config-key">{{ config.key }}</span>
                    <span class="config-desc">{{ config.description }}</span>
                  </div>
                  <div class="config-right">
                    <el-tag v-if="config.value && !config.isSecret" type="success" size="small">
                      {{ config.value }}
                    </el-tag>
                    <el-tag v-else-if="config.isSecret && config.value" type="warning" size="small">
                      <i class="fa fa-lock"></i> 已设置
                    </el-tag>
                    <el-tag v-else type="info" size="small">
                      <i class="fa fa-edit"></i> 需填写
                    </el-tag>
                  </div>
                </div>
              </div>
            </el-card>
          </div>
        </el-tab-pane>
      </el-tabs>
      
      <template #footer>
        <el-button @click="showTemplateDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          :disabled="!selectedTemplate"
          :loading="applyingTemplate"
          @click="applyTemplate"
        >
          应用模板
        </el-button>
      </template>
    </el-dialog>
    </PermissionGuard>
  </div>
</template>

<script setup lang="ts">
/**
 * AIConfigView AI配置管理视图组件
 *
 * 功能说明：
 * 本组件用于管理AI分析功能的各项配置，包括LLM提供商、模型、API密钥等设置。
 *
 * 核心功能：
 * 1. 配置列表管理：
 *    - 展示所有配置项（配置键、值、类型、分类、描述、状态）
 *    - 支持按分类和状态筛选
 *    - 敏感信息掩码显示（API密钥等）
 *
 * 2. 配置编辑：
 *    - 新增配置
 *    - 编辑现有配置
 *    - 删除配置
 *    - 表单验证
 *
 * 3. 配置模板：
 *    - LLM提供商模板（DashScope、DeepSeek、Ollama）
 *    - 数据源配置模板
 *    - 一键应用模板
 *
 * 数据流向：
 * 1. 组件挂载时加载配置列表和分类
 * 2. 用户操作（增删改）后更新后端
 * 3. 应用模板时批量创建配置项
 *
 * 依赖API：
 * - fetchAIConfigList: 获取配置列表
 * - fetchAIConfigCategories: 获取配置分类
 * - saveAIConfig: 保存配置
 * - deleteAIConfig: 删除配置
 */

import { onMounted, reactive, ref, nextTick, computed } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import type { FormInstance, FormRules } from 'element-plus';
import PermissionGuard from '@/components/PermissionGuard.vue';
import { useUserStore } from '@/stores/user';
// 不再使用加密功能，AI key 以明文存储，仅显示时掩码
import {
  deleteAIConfig,
  fetchAIConfig,
  fetchAIConfigCategories,
  fetchAIConfigList,
  saveAIConfig,
  type AIConfig
} from '@/api/modules/aiConfig';

const userStore = useUserStore();
const configList = ref<AIConfig[]>([]);
const categories = ref<string[]>([]);
const loading = ref(false);
const saving = ref(false);
const filterCategory = ref<string>('');
const filterActive = ref<string>('');

const dialogVisible = ref(false);
const dialogTitle = ref('新增配置');
const formRef = ref<FormInstance>();

// 存储原始值（用于判断是否需要解密）
const originalConfigValue = ref<string>('');

// 模板相关
const showTemplateDialog = ref(false);
const selectedTemplate = ref<any>(null);
const applyingTemplate = ref(false);
const templateTab = ref('llm');

const formData = reactive<AIConfig>({
  config_key: '',
  config_value: '',
  config_type: 'string',
  description: '',
  category: 'general',
  is_active: true
});

// 计算加密密钥
// 不再使用加密功能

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
    
    const res: any = await fetchAIConfigList(params);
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
    const res: any = await fetchAIConfigCategories();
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
  await setFormData(row);
};

const setFormData = async (row: AIConfig) => {
  formData.id = row.id;
  formData.config_key = row.config_key || '';
  formData.config_type = row.config_type || 'string';
  formData.description = row.description || '';
  formData.category = row.category || 'general';
  formData.is_active = row.is_active !== undefined ? Boolean(row.is_active) : true;
  
  // 直接使用原始值，不再解密（AI key 以明文存储）
  formData.config_value = row.config_value || '';
  originalConfigValue.value = row.config_value || '';
  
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
    
    const res: any = await deleteAIConfig(row.id);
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
    
    // 准备保存的数据，直接保存原始值，不再加密
    const saveData: any = { ...formData };
    
    const res = await saveAIConfig(saveData);
    if ((res as any).status === 'success') {
      ElMessage.success((res as any).message || '保存成功');
      dialogVisible.value = false;
      loadConfigList();
      loadCategories();
    } else {
      ElMessage.error((res as any).message || '保存失败');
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
  originalConfigValue.value = '';
  formRef.value?.clearValidate();
};

// 配置模板定义
interface ConfigTemplate {
  id: string;
  name: string;
  description: string;
  icon: string;
  configs: Array<{
    key: string;
    value: string;
    type: string;
    description: string;
    category: string;
    isSecret?: boolean;
  }>;
}

// LLM 提供商模板
const llmTemplates: ConfigTemplate[] = [
  {
    id: 'dashscope',
    name: 'DashScope (阿里百炼)',
    description: '使用阿里云 DashScope 服务，支持通义千问系列模型',
    icon: 'fa fa-cloud',
    configs: [
      {
        key: 'llm_provider_default',
        value: 'dashscope',
        type: 'string',
        description: '默认 LLM 提供商',
        category: 'llm'
      },
      {
        key: 'llm_model_dashscope',
        value: 'qwen-plus',
        type: 'string',
        description: 'DashScope 默认模型',
        category: 'llm'
      },
      {
        key: 'api_key_dashscope',
        value: '',
        type: 'string',
        description: 'DashScope API 密钥（必填）',
        category: 'api_keys',
        isSecret: true
      }
    ]
  },
  {
    id: 'deepseek',
    name: 'DeepSeek',
    description: '使用 DeepSeek 服务，高性价比的 AI 模型',
    icon: 'fa fa-rocket',
    configs: [
      {
        key: 'llm_provider_default',
        value: 'deepseek',
        type: 'string',
        description: '默认 LLM 提供商',
        category: 'llm'
      },
      {
        key: 'llm_model_deepseek',
        value: 'deepseek-chat',
        type: 'string',
        description: 'DeepSeek 默认模型',
        category: 'llm'
      },
      {
        key: 'api_key_deepseek',
        value: '',
        type: 'string',
        description: 'DeepSeek API 密钥（必填）',
        category: 'api_keys',
        isSecret: true
      }
    ]
  },
  {
    id: 'ollama',
    name: 'Ollama (本地模型)',
    description: '使用本地 Ollama 服务，支持多种开源模型，无需 API 密钥。项目内 AI 对话、AI 分析等所有 Ollama 相关配置均由此处统一获取。',
    icon: 'fa fa-server',
    configs: [
      {
        key: 'llm_provider_default',
        value: 'ollama',
        type: 'string',
        description: '默认 LLM 提供商（设为 ollama 后，未指定提供商时将使用 Ollama）',
        category: 'llm'
      },
      {
        key: 'llm_model_ollama',
        value: 'qwen3:30b',
        type: 'string',
        description: 'Ollama 默认模型（如：qwen3:30b, qwen2.5, llama3.1 等）',
        category: 'llm'
      },
      {
        key: 'ollama_base_url',
        value: 'http://localhost:11435',
        type: 'string',
        description: 'Ollama 服务地址（默认端口 11435，远程可填 http://主机:11435）',
        category: 'llm'
      },
      {
        key: 'ollama_auto_start',
        value: 'true',
        type: 'boolean',
        description: '是否自动尝试启动本地 Ollama 服务',
        category: 'llm'
      }
    ]
  },
];

// 数据源配置模板
const dataSourceTemplates: ConfigTemplate[] = [
  {
    id: 'data_source_akshare',
    name: 'AKShare 优先',
    description: '使用 AKShare 作为主要数据源，Tushare 作为备用',
    icon: 'fa fa-database',
    configs: [
      {
        key: 'data_source_primary',
        value: 'akshare',
        type: 'string',
        description: '主要数据源',
        category: 'data_source'
      },
      {
        key: 'data_source_backup',
        value: 'tushare',
        type: 'string',
        description: '备用数据源',
        category: 'data_source'
      },
      {
        key: 'data_cache_enabled',
        value: 'true',
        type: 'boolean',
        description: '是否启用数据缓存',
        category: 'data_source'
      },
      {
        key: 'data_cache_ttl',
        value: '3600',
        type: 'number',
        description: '数据缓存过期时间（秒）',
        category: 'data_source'
      },
      {
        key: 'tushare_token',
        value: '',
        type: 'string',
        description: 'Tushare API Token（可选，用于备用数据源）',
        category: 'api_keys',
        isSecret: true
      }
    ]
  },
  {
    id: 'data_source_tushare',
    name: 'Tushare 优先',
    description: '使用 Tushare 作为主要数据源，AKShare 作为备用',
    icon: 'fa fa-table',
    configs: [
      {
        key: 'data_source_primary',
        value: 'tushare',
        type: 'string',
        description: '主要数据源',
        category: 'data_source'
      },
      {
        key: 'data_source_backup',
        value: 'akshare',
        type: 'string',
        description: '备用数据源',
        category: 'data_source'
      },
      {
        key: 'data_cache_enabled',
        value: 'true',
        type: 'boolean',
        description: '是否启用数据缓存',
        category: 'data_source'
      },
      {
        key: 'data_cache_ttl',
        value: '3600',
        type: 'number',
        description: '数据缓存过期时间（秒）',
        category: 'data_source'
      },
      {
        key: 'tushare_token',
        value: '',
        type: 'string',
        description: 'Tushare API Token（必填，用于主要数据源）',
        category: 'api_keys',
        isSecret: true
      }
    ]
  },
  {
    id: 'data_source_akshare_only',
    name: '仅使用 AKShare',
    description: '仅使用 AKShare 数据源，无需 API Token',
    icon: 'fa fa-server',
    configs: [
      {
        key: 'data_source_primary',
        value: 'akshare',
        type: 'string',
        description: '主要数据源',
        category: 'data_source'
      },
      {
        key: 'data_source_backup',
        value: 'akshare',
        type: 'string',
        description: '备用数据源',
        category: 'data_source'
      },
      {
        key: 'data_cache_enabled',
        value: 'true',
        type: 'boolean',
        description: '是否启用数据缓存',
        category: 'data_source'
      },
      {
        key: 'data_cache_ttl',
        value: '3600',
        type: 'number',
        description: '数据缓存过期时间（秒）',
        category: 'data_source'
      }
    ]
  },
  {
    id: 'financial_report_tavily',
    name: '财务报告 - Tavily 搜索',
    description: '深度研究报告模块使用的 Tavily 新闻搜索 API Key',
    icon: 'fa fa-search',
    configs: [
      {
        key: 'api_key_tavily',
        value: '',
        type: 'string',
        description: 'Tavily API Key（用于财务报告深度研究中的新闻检索）',
        category: 'api_keys',
        isSecret: true
      }
    ]
  }
];

// 所有模板（用于兼容）
const configTemplates = [...llmTemplates, ...dataSourceTemplates];

// 应用模板
const applyTemplate = async () => {
  if (!selectedTemplate.value) return;
  
  try {
    await ElMessageBox.confirm(
      `确定要应用「${selectedTemplate.value.name}」模板吗？这将创建或更新相关配置项。`,
      '确认应用模板',
      { type: 'info' }
    );
    
    applyingTemplate.value = true;
    const template = selectedTemplate.value;
    let successCount = 0;
    let errorCount = 0;
    
    // 批量应用配置，直接保存原始值，不再加密
    for (const config of template.configs) {
      try {
        const saveData: any = {
          config_key: config.key,
          config_value: config.value,
          config_type: config.type,
          description: config.description,
          category: config.category,
          is_active: true
        };
        
        await saveAIConfig(saveData);
        successCount++;
      } catch (error: any) {
        console.error(`保存配置 ${config.key} 失败:`, error);
        // 如果是已存在的配置，尝试更新
        if (error.response?.data?.message?.includes('已存在')) {
          try {
            // 先获取现有配置
            const existing: any = await fetchAIConfig(undefined, config.key);
            if (existing.status === 'success' && existing.data) {
              const existingData = existing.data;
              const updateData: AIConfig = {
                ...existingData,
                config_value: config.value,
                description: config.description,
                category: config.category,
                is_active: true
              };
              await saveAIConfig(updateData);
              successCount++;
            } else {
              errorCount++;
            }
          } catch (updateError) {
            errorCount++;
          }
        } else {
          errorCount++;
        }
      }
    }
    
    if (successCount > 0) {
      ElMessage.success(`模板应用成功！已创建/更新 ${successCount} 个配置项${errorCount > 0 ? `，${errorCount} 个失败` : ''}`);
      showTemplateDialog.value = false;
      selectedTemplate.value = null;
      templateTab.value = 'llm'; // 重置到第一个标签页
      await loadConfigList();
      await loadCategories();
    } else {
      ElMessage.error('模板应用失败，请检查配置');
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('应用模板失败:', error);
      ElMessage.error('应用模板失败');
    }
  } finally {
    applyingTemplate.value = false;
  }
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

/* 顶部横幅 - 与其他页面统一 */
.hero-banner {
  margin-bottom: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  border-radius: 8px;
  overflow: hidden;
}

.hero-banner :deep(.el-card__body) {
  padding: 30px 20px;
}

.hero-content {
  text-align: center;
  color: white;
}

.banner-title {
  font-size: 32px;
  font-weight: bold;
  margin: 0 0 10px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 15px;
  color: white;

  .banner-icon {
    font-size: 36px;
  }
}

.banner-subtitle {
  font-size: 16px;
  margin: 0 0 20px 0;
  opacity: 0.9;
  color: white;
}

.banner-stats {
  margin-top: 20px;
  
  :deep(.el-statistic) {
    .el-statistic__head {
      color: rgba(255, 255, 255, 0.8);
      font-size: 14px;
    }
    
    .el-statistic__number {
      color: white;
      font-size: 24px;
      font-weight: bold;
    }
  }
}

.hero-tagline {
  letter-spacing: 0.2em;
  font-size: 0.85rem;
  text-transform: uppercase;
  color: #6366f1;
  text-align: left;
}

.hero-tagline h2{
  text-align: left;
}

.hero-desc {
  color: #475467;
  line-height: 1.8;
  text-align: left;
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

/* 模板相关样式 */
:deep(.template-dialog) {
  .el-dialog__body {
    padding: 20px;
  }
}

.template-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-height: 600px;
  overflow-y: auto;
  padding: 4px 0;
}

.template-list::-webkit-scrollbar {
  width: 6px;
}

.template-list::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.template-list::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.template-list::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

.template-card {
  cursor: pointer;
  transition: all 0.3s ease;
  border: 2px solid #e4e7ed;
  border-radius: 12px;
  overflow: hidden;
}

.template-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(64, 158, 255, 0.15);
  border-color: #409eff;
}

.template-card.template-selected {
  border-color: #409eff;
  background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
  box-shadow: 0 4px 16px rgba(64, 158, 255, 0.2);
}

.template-header {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 4px 0;
}

.template-icon {
  width: 56px;
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 14px;
  color: white;
  font-size: 26px;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.template-info {
  flex: 1;
  min-width: 0;
}

.template-info h3 {
  margin: 0 0 6px 0;
  font-size: 1.15rem;
  font-weight: 600;
  color: #303133;
  line-height: 1.4;
}

.template-info p {
  margin: 0;
  font-size: 0.9rem;
  color: #606266;
  line-height: 1.5;
}

.template-header :deep(.el-radio) {
  margin-right: 0;
  flex-shrink: 0;
}

.template-configs {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 12px;
}

.config-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background-color: #ffffff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  transition: all 0.2s ease;
}

.config-item:hover {
  background-color: #f8f9fa;
  border-color: #d0d7de;
}

.config-item.config-secret {
  background: linear-gradient(135deg, #fff7ed 0%, #fffbeb 100%);
  border-color: #fed7aa;
}

.config-item.config-secret:hover {
  background: linear-gradient(135deg, #ffedd5 0%, #fef3c7 100%);
}

.config-left {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.config-key {
  font-weight: 600;
  color: #303133;
  font-size: 0.9rem;
  font-family: 'Courier New', monospace;
}

.config-desc {
  font-size: 0.85rem;
  color: #606266;
  line-height: 1.4;
}

.config-right {
  flex-shrink: 0;
  margin-left: 12px;
}

.config-right :deep(.el-tag) {
  font-size: 0.85rem;
  padding: 6px 12px;
  border-radius: 6px;
}

.config-right :deep(.el-tag i) {
  margin-right: 4px;
}

@media (max-width: 768px) {
  .hero-banner {
    .hero-content {
      .banner-title {
        font-size: 24px;
        flex-direction: column;
        gap: 10px;

        .banner-icon {
          font-size: 28px;
        }
      }

      .banner-subtitle {
        font-size: 14px;
      }

      .banner-stats {
        :deep(.el-statistic) {
          .el-statistic__number {
            font-size: 20px;
          }
        }
      }
    }
  }

  .template-header {
    flex-wrap: wrap;
  }
  
  .template-icon {
    width: 40px;
    height: 40px;
    font-size: 20px;
  }
}
</style>

