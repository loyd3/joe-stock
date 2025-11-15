<template>
  <div class="indicators-view">
    <el-card shadow="hover" class="controls-card">
      <template #header>
        <div class="section-header">
          <span>技术指标 / K 线展示</span>
          <el-tag type="info" effect="plain">
            数据来源：/joestock/data/indicators
          </el-tag>
        </div>
      </template>
      <el-form label-width="70px" :inline="true" class="query-form">
        <el-form-item label="代码">
          <el-input v-model="query.code" placeholder="如 600519" />
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker
            v-model="query.date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="可选"
          />
        </el-form-item>
        <el-form-item label="名称">
          <el-input v-model="query.name" placeholder="可选" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="applyQuery">
            <i class="fa fa-search" /> 载入
          </el-button>
          <el-button @click="resetQuery">重置</el-button>
        </el-form-item>
        <el-form-item>
          <el-button
            type="warning"
            :disabled="!params.code"
            :loading="attentionLoading"
            @click="toggleAttention"
          >
            <i class="fa" :class="isAttention ? 'fa-star' : 'fa-star-o'" />
            {{ isAttention ? '取关' : '关注' }}
          </el-button>
        </el-form-item>
      </el-form>
      <el-descriptions :column="3" border size="small">
        <el-descriptions-item label="代码">{{ params.code || '-' }}</el-descriptions-item>
        <el-descriptions-item label="名称">{{ params.name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="日期">{{ params.date || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="section-header">
          <span>指标图表</span>
          <el-button text type="primary" :disabled="!params.code" @click="loadComponents">
            <i class="fa fa-refresh" /> 刷新
          </el-button>
        </div>
      </template>
      <el-empty v-if="!params.code && !loading" description="请输入代码并点击载入" />
      <el-skeleton v-else-if="loading" rows="6" animated />
      <el-alert v-else-if="error" type="error" :title="error" show-icon :closable="false" />
      <el-empty
        v-else-if="!components.length"
        description="未生成图形，请检查参数或稍后重试"
      />
      <div v-else class="bokeh-grid">
        <div
          v-for="(component, index) in components"
          :key="index"
          class="bokeh-wrapper"
          :id="`bokeh-container-${index}`"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus';
import { nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import http from '@/api/http';

interface IndicatorComponent {
  div: string;
  script: string;
}

declare global {
  interface Window {
    Bokeh?: {
      set_log_level?: (level: string) => void;
    };
  }
}

const route = useRoute();
const router = useRouter();

const params = reactive({
  code: (route.query.code as string) || '',
  date: (route.query.date as string) || '',
  name: (route.query.name as string) || ''
});

const query = reactive({ ...params });
const components = ref<IndicatorComponent[]>([]);
const loading = ref(false);
const attentionLoading = ref(false);
const isAttention = ref(false);
const error = ref('');

const appendedScripts: HTMLScriptElement[] = [];

const cleanScripts = () => {
  appendedScripts.forEach(script => script.remove());
  appendedScripts.length = 0;
};

const loadScript = (src: string) =>
  new Promise<void>((resolve, reject) => {
    if (document.querySelector(`script[data-bokeh="${src}"]`)) {
      resolve();
      return;
    }
    const script = document.createElement('script');
    script.src = src;
    script.type = 'text/javascript';
    script.dataset.bokeh = src;
    script.onload = () => resolve();
    script.onerror = (err) => {
      console.error(`Failed to load script: ${src}`, err);
      reject(new Error(`Failed to load script: ${src}`));
    };
    document.body.appendChild(script);
  });

const ensureBokeh = async () => {
  await loadScript('/static/js/bokeh-3.2.2.min.js');
  await loadScript('/static/js/bokeh-widgets-3.2.2.min.js');
  if (window.Bokeh) {
    window.Bokeh.set_log_level?.('error');
  }
};

const renderComponents = async () => {
  cleanScripts();
  await nextTick();
  components.value.forEach((component, index) => {
    const mount = document.getElementById(`bokeh-container-${index}`);
    if (!mount) return;
    
    // 验证 component 数据格式
    if (!component || typeof component !== 'object') {
      console.error(`Invalid component at index ${index}:`, component);
      mount.innerHTML = '<div class="error">组件数据格式错误</div>';
      return;
    }
    
    // 验证 script 内容，确保不是 HTML
    if (!component.script || typeof component.script !== 'string') {
      console.error(`Invalid script at index ${index}:`, component.script);
      mount.innerHTML = '<div class="error">脚本数据格式错误</div>';
      return;
    }
    
    // 检查 script 是否包含 HTML 标签（可能是错误页面）
    if (component.script.trim().startsWith('<')) {
      console.error(`Script contains HTML at index ${index}, likely an error page`);
      mount.innerHTML = '<div class="error">服务器返回了错误页面，请检查 API 响应</div>';
      return;
    }
    
    try {
      // 设置 div 内容
      if (component.div && typeof component.div === 'string') {
        mount.innerHTML = component.div;
      }
      
      // 创建并执行脚本
      const script = document.createElement('script');
      script.text = component.script;
      script.type = 'text/javascript';
      document.body.appendChild(script);
      appendedScripts.push(script);
    } catch (err) {
      console.error(`Error rendering component at index ${index}:`, err);
      mount.innerHTML = '<div class="error">渲染组件时出错</div>';
    }
  });
};

const loadComponents = async () => {
  if (!params.code) {
    error.value = '请先输入代码';
    components.value = [];
    return;
  }
  loading.value = true;
  error.value = '';
  try {
    await ensureBokeh();
    const res = await http.get('/data/indicators', {
      params: {
        code: params.code,
        date: params.date,
        name: params.name,
        format: 'json'
      }
    });
    // 验证响应格式
    if (!res || typeof res !== 'object') {
      throw new Error('服务器返回了无效的响应格式');
    }
    
    if (res.status !== 'success') {
      throw new Error(res.message || '加载失败');
    }
    
    // 验证 components 数据
    if (!Array.isArray(res.components)) {
      console.error('Invalid components format:', res.components);
      throw new Error('服务器返回的数据格式不正确');
    }
    
    components.value = res.components || [];
    if (!components.value.length) {
      error.value = '未返回图形数据';
    } else {
      await renderComponents();
    }
  } catch (err: any) {
    console.error('Error loading components:', err);
    error.value = err?.message || '加载失败';
    components.value = [];
  } finally {
    loading.value = false;
  }
};

const syncParamsFromRoute = () => {
  params.code = (route.query.code as string) || '';
  params.date = (route.query.date as string) || '';
  params.name = (route.query.name as string) || '';
  query.code = params.code;
  query.date = params.date;
  query.name = params.name;
  isAttention.value = false;
};

const applyQuery = () => {
  if (!query.code) {
    ElMessage.warning('请输入代码');
    return;
  }
  router.push({
    path: '/indicators',
    query: {
      code: query.code,
      ...(query.date ? { date: query.date } : {}),
      ...(query.name ? { name: query.name } : {})
    }
  });
};

const resetQuery = () => {
  query.code = '';
  query.date = '';
  query.name = '';
};

const toggleAttention = async () => {
  if (!params.code) return;
  attentionLoading.value = true;
  try {
    await http.get('/control/attention', {
      params: {
        code: params.code,
        otype: isAttention.value ? '1' : '0'
      }
    });
    isAttention.value = !isAttention.value;
    ElMessage.success(isAttention.value ? '已加入关注' : '已取消关注');
  } catch (error) {
    ElMessage.error('操作失败');
  } finally {
    attentionLoading.value = false;
  }
};

watch(
  () => route.query,
  () => {
    syncParamsFromRoute();
    if (params.code) {
      loadComponents();
    } else {
      components.value = [];
      error.value = '';
    }
  },
  { immediate: true }
);

onMounted(() => {
  if (params.code) {
    loadComponents();
  }
});

onBeforeUnmount(() => {
  cleanScripts();
});
</script>

<style scoped>
.indicators-view {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.controls-card {
  border-radius: 20px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 600;
}

.query-form {
  margin-bottom: 16px;
}

.bokeh-grid {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.bokeh-wrapper {
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 12px;
  background: #fff;
  overflow-x: auto;
}

.error {
  padding: 16px;
  color: #f56c6c;
  background: #fef0f0;
  border: 1px solid #fbc4c4;
  border-radius: 8px;
  text-align: center;
}
</style>

