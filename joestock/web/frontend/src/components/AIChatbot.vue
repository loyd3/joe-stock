<template>
  <div class="ai-chatbot" :class="{ 'chatbot-open': isOpen }">
    <!-- 右下角聊天图标 -->
    <div 
      class="chat-icon" 
      :class="{ 'chat-icon--active': isOpen }"
      @click="toggleChat"
    >
      <el-icon v-if="!isOpen" :size="28">
        <ChatDotRound />
      </el-icon>
      <el-icon v-else :size="28">
        <Close />
      </el-icon>
    </div>

    <!-- 右侧聊天框 -->
    <transition name="slide-left">
      <div v-if="isOpen" class="chat-panel" :style="{ width: `${chatPanelWidth}px` }">
        <!-- 拖动调整宽度的手柄 -->
        <div 
          class="chat-panel__resizer"
          :class="{ 'chat-panel__resizer--dragging': isResizing }"
          @mousedown="handleResizeStart"
        >
          <div class="chat-panel__resizer-handle">
            <div class="chat-panel__resizer-dots">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        </div>
        <div class="chat-header">
          <div class="chat-header__left">
            <el-button 
              text 
              class="chat-header__menu"
              @click="showConversationList = !showConversationList"
            >
              <el-icon :size="18"><Document /></el-icon>
            </el-button>
            <div class="chat-header__title">
              <span>{{ currentConversationTitle }}</span>
            </div>
          </div>
          <div class="chat-header__right">
            <el-button 
              v-if="currentConversationId && currentMessages.length > 0"
              text 
              class="chat-header__clear"
              @click="clearMessages"
              title="清除消息"
            >
              <el-icon :size="18"><Delete /></el-icon>
            </el-button>
            <el-button 
              text 
              class="chat-header__new"
              @click="createNewConversation"
              title="新对话"
            >
              <el-icon :size="18"><Plus /></el-icon>
            </el-button>
            <el-button 
              text 
              class="chat-header__close"
              @click="toggleChat"
              title="关闭"
            >
              <el-icon :size="18"><Close /></el-icon>
            </el-button>
          </div>
        </div>

        <!-- 对话列表侧边栏 -->
        <transition name="slide-right">
          <div v-if="showConversationList" class="conversation-list">
            <div class="conversation-list__header">
              <span>对话历史</span>
              <el-button 
                text 
                size="small"
                @click="showConversationList = false"
              >
                <el-icon :size="16"><Close /></el-icon>
              </el-button>
            </div>
            <div class="conversation-list__content">
              <div 
                v-for="conversation in conversations" 
                :key="conversation.id"
                class="conversation-item"
                :class="{ 'conversation-item--active': conversation.id === currentConversationId }"
                @click="switchConversation(conversation.id)"
              >
                <div class="conversation-item__content" @click.stop>
                  <div v-if="!editingConversationId || editingConversationId !== conversation.id" class="conversation-item__title">
                    <el-button 
                      text 
                      size="small"
                      class="conversation-item__edit"
                      @click.stop="startEditTitle(conversation.id)"
                    >
                      <el-icon :size="14"><Edit /></el-icon>
                    </el-button>
                    {{ conversation.title }}
                    
                  </div>
                  <div v-else class="conversation-item__title-edit">
                    <el-input 
                      v-model="editingTitle" 
                      size="small"
                      @blur="saveEditTitle"
                      @keyup.enter="saveEditTitle"
                      @keyup.esc="cancelEditTitle"
                      ref="titleInputRef"
                    />
                  </div>
                  <div class="conversation-item__time">{{ formatConversationTime(conversation.updatedAt) }}</div>
                </div>
                <el-button 
                  text 
                  size="small"
                  class="conversation-item__delete"
                  @click.stop="deleteConversation(conversation.id)"
                >
                  <el-icon :size="14"><Delete /></el-icon>
                </el-button>
              </div>
              <div v-if="conversations.length === 0" class="conversation-list__empty">
                暂无对话记录
              </div>
            </div>
          </div>
        </transition>

        <div ref="chatBodyRef" class="chat-body">
          <div 
            v-for="(message, index) in currentMessages" 
            :key="index"
            class="chat-message"
            :class="{
              'chat-message--user': message.role === 'user',
              'chat-message--assistant': message.role === 'assistant'
            }"
          >
            <div class="chat-message__avatar">
              <el-icon v-if="message.role === 'user'" :size="20">
                <User />
              </el-icon>
              <el-icon v-else :size="20">
                <Service />
              </el-icon>
            </div>
            <div class="chat-message__content">
              <!-- 如果消息内容为空且正在加载，显示加载状态 -->
              <div v-if="message.role === 'assistant' && !message.content && isLoading" class="chat-message__text">
                <el-icon class="is-loading" :size="16"><Loading /></el-icon>
                <span style="margin-left: 8px;">AI 正在思考中...</span>
              </div>
              <!-- 否则显示消息内容 -->
              <div v-else-if="message.content" class="chat-message__text" v-html="formatMessage(message.content)"></div>
              <!-- 时间戳只在有内容或加载时显示 -->
              <div v-if="message.content || (message.role === 'assistant' && isLoading)" class="chat-message__time">{{ formatTime(message.timestamp) }}</div>
            </div>
          </div>
        </div>

        <div class="chat-footer">
          <div class="chat-input-wrapper">
            <el-input
              v-model="inputMessage"
              type="textarea"
              :rows="3"
              :disabled="isLoading"
              resize="none"
              placeholder="输入您的问题... (Enter 发送, Shift+Enter 换行, Ctrl/Cmd+K 新对话)"
              @keydown="handleKeyDown"
            />
          </div>
          <div class="chat-footer-options">
            <div class="chat-model-selector">
              <span class="chat-option-label">模型：</span>
              <el-select
                v-model="selectedModel"
                :disabled="isLoading"
                size="small"
                placeholder="选择模型"
                style="flex: 1; min-width: 120px;"
                popper-class="chat-model-selector-popper"
              >
                <el-option
                  v-for="model in availableModels"
                  :key="model.value"
                  :label="model.label"
                  :value="model.value"
                  class="chat-model-option"
                >
                  <div class="chat-model-option-content">
                    <span class="chat-model-option-label">{{ model.label }}</span>
                    <el-tag size="small" type="info" effect="plain" class="chat-model-option-tag">
                      {{ model.provider }}
                    </el-tag>
                  </div>
                </el-option>
              </el-select>
            </div>
            <div class="chat-web-search-toggle">
              <el-switch
                v-model="enableWebSearch"
                active-text="联网搜索"
                inactive-text=""
                :disabled="isLoading"
                size="small"
              />
            </div>
          </div>
          <div class="chat-actions">
            <el-button 
              type="primary" 
              :loading="isLoading"
              :disabled="!inputMessage.trim()"
              @click="sendMessage"
            >
              发送
            </el-button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
/**
 * AI聊天机器人组件
 *
 * 功能特性：
 * - 浮动聊天图标，点击展开/收起聊天面板
 * - 支持多对话管理（创建、切换、删除、重命名）
 * - 消息支持Markdown渲染（代码块、表格、列表等）
 * - 支持多种AI模型切换（DeepSeek、Qwen、Claude、Ollama等）
 * - 支持联网搜索功能
 * - 流式消息传输，实时显示AI回复
 * - 可拖动调整面板宽度
 * - 键盘快捷键支持（Enter发送、Shift+Enter换行、Ctrl+K新对话）
 * - 响应式设计，适配移动端
 */

import { ref, nextTick, watch, computed, onUnmounted } from 'vue';
import { ChatDotRound, Close, User, Service, Loading, Plus, Document, Delete, Edit } from '@element-plus/icons-vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { sendChatMessage, getConversations, getConversationMessages, clearConversationMessages, deleteConversation as deleteConversationApi } from '@/api/modules/chatbot';

/**
 * 聊天消息接口
 */
interface ChatMessage {
  /** 消息角色：user=用户，assistant=AI助手 */
  role: 'user' | 'assistant';
  /** 消息内容 */
  content: string;
  /** 时间戳 */
  timestamp: number;
}

/**
 * 对话接口
 */
interface Conversation {
  /** 对话ID */
  id: string;
  /** 对话标题 */
  title: string;
  /** 消息列表 */
  messages: ChatMessage[];
  /** 创建时间 */
  createdAt: number;
  /** 更新时间 */
  updatedAt: number;
}

/**
 * 模型选项接口
 */
interface ModelOption {
  /** 显示标签 */
  label: string;
  /** 模型值 */
  value: string;
  /** 提供商名称 */
  provider: string;
  /** 后端使用的提供商键名 */
  providerKey: string;
}

// ==================== 响应式状态 ====================

/** 聊天面板是否打开 */
const isOpen = ref(false);
/** 输入框内容 */
const inputMessage = ref('');
/** 是否正在加载AI回复 */
const isLoading = ref(false);
/** 聊天内容区域引用 */
const chatBodyRef = ref<HTMLElement | null>(null);
/** 是否显示对话列表 */
const showConversationList = ref(false);
/** 正在编辑标题的对话ID */
const editingConversationId = ref<string | null>(null);
/** 编辑中的标题内容 */
const editingTitle = ref('');
/** 标题输入框引用 */
const titleInputRef = ref<InstanceType<any> | null>(null);
/** 是否启用网络搜索 */
const enableWebSearch = ref(false);
/** 聊天面板宽度，默认420px */
const chatPanelWidth = ref(420);
/** 是否正在调整面板大小 */
const isResizing = ref(false);
/** 开始调整时的X坐标 */
const resizeStartX = ref(0);
/** 开始调整时的宽度 */
const resizeStartWidth = ref(420);

// ==================== 模型配置 ====================

/**
 * 可用模型列表
 * 包含DeepSeek、DashScope(Qwen)、Anthropic(Claude)、Ollama等提供商的模型
 */
const availableModels: ModelOption[] = [
  { label: 'DeepSeek Chat', value: 'deepseek-chat', provider: 'DeepSeek', providerKey: 'deepseek' },
  { label: 'DeepSeek Coder', value: 'deepseek-coder', provider: 'DeepSeek', providerKey: 'deepseek' },
  { label: 'Qwen Turbo', value: 'qwen-turbo', provider: 'DashScope', providerKey: 'dashscope' },
  { label: 'Qwen Plus', value: 'qwen-plus', provider: 'DashScope', providerKey: 'dashscope' },
  { label: 'Qwen Max', value: 'qwen-max', provider: 'DashScope', providerKey: 'dashscope' },
  { label: 'Claude 3 Haiku', value: 'claude-3-haiku-20240307', provider: 'Anthropic', providerKey: 'anthropic' },
  { label: 'Qwen 3 (Ollama)', value: 'qwen3:30b', provider: 'Ollama', providerKey: 'ollama' },
];

/** 当前选中的模型，默认DeepSeek Chat */
const selectedModel = ref('deepseek-chat');

// ==================== 对话管理 ====================

/** 对话列表 */
const conversations = ref<Conversation[]>([]);
/** 当前对话ID */
const currentConversationId = ref<string | null>(null);

/**
 * 当前对话的消息列表（计算属性）
 */
const currentMessages = computed(() => {
  if (!currentConversationId.value) return [];
  const conversation = conversations.value.find(c => c.id === currentConversationId.value);
  return conversation?.messages || [];
});

/**
 * 当前对话的标题（计算属性）
 */
const currentConversationTitle = computed(() => {
  if (!currentConversationId.value) return 'AI 助手';
  const conversation = conversations.value.find(c => c.id === currentConversationId.value);
  return conversation?.title || 'AI 助手';
});

// ==================== 键盘快捷键处理 ====================

/**
 * 处理输入框键盘事件
 * - Enter: 发送消息（不按Shift时）
 * - Ctrl/Cmd + K: 创建新对话
 * - Ctrl/Cmd + Enter: 发送消息（备用）
 * - Shift + Enter: 换行
 */
const handleKeyDown = (event: Event) => {
  const keyEvent = event as KeyboardEvent;
  
  // Enter 键：发送消息（不按 Shift）
  if (keyEvent.key === 'Enter' && !keyEvent.shiftKey && !keyEvent.ctrlKey && !keyEvent.metaKey) {
    keyEvent.preventDefault();
    if (!isLoading.value && inputMessage.value.trim()) {
      sendMessage();
    }
  }
  // Ctrl/Cmd + K：创建新对话
  else if ((keyEvent.ctrlKey || keyEvent.metaKey) && keyEvent.key === 'k') {
    keyEvent.preventDefault();
    if (!isLoading.value) {
      createNewConversation();
    }
  }
  // Ctrl/Cmd + Enter：发送消息（备用快捷键）
  else if ((keyEvent.ctrlKey || keyEvent.metaKey) && keyEvent.key === 'Enter') {
    keyEvent.preventDefault();
    if (!isLoading.value && inputMessage.value.trim()) {
      sendMessage();
    }
  }
};

/**
 * 处理全局键盘事件（当聊天框打开时）
 * - Escape: 关闭聊天框（当输入框没有焦点时）
 */
const handleGlobalKeyDown = (event: KeyboardEvent) => {
  if (event.key === 'Escape' && isOpen.value && !isLoading.value) {
    const activeElement = document.activeElement;
    if (!activeElement || activeElement.tagName !== 'TEXTAREA') {
      toggleChat();
    }
  }
};

// 监听聊天框打开状态，添加/移除全局键盘事件监听
watch(isOpen, (newVal) => {
  if (newVal) {
    document.addEventListener('keydown', handleGlobalKeyDown);
  } else {
    document.removeEventListener('keydown', handleGlobalKeyDown);
  }
});

// 组件卸载时清理事件监听
onUnmounted(() => {
  document.removeEventListener('keydown', handleGlobalKeyDown);
  document.removeEventListener('mousemove', handleResizeMove);
  document.removeEventListener('mouseup', handleResizeEnd);
});

// ==================== 对话操作方法 ====================

/**
 * 创建新对话
 * 创建一个新的对话并设置为当前对话
 */
const createNewConversation = () => {
  const newId = `conv_${Date.now()}`;
  const conversationCount = conversations.value.length + 1;
  const newConversation: Conversation = {
    id: newId,
    title: `新对话 ${conversationCount}`,
    messages: [{
      role: 'assistant',
      content: '您好！我是 AI 股票分析助手，可以帮您分析股票、解答投资问题。有什么可以帮您的吗？',
      timestamp: Date.now()
    }],
    createdAt: Date.now(),
    updatedAt: Date.now()
  };
  conversations.value.unshift(newConversation);
  currentConversationId.value = newId;
  showConversationList.value = false;
  nextTick(() => {
    scrollToBottom();
  });
};

/**
 * 切换对话
 * @param conversationId - 要切换到的对话ID
 */
const switchConversation = async (conversationId: string) => {
  currentConversationId.value = conversationId;
  showConversationList.value = false;
  
  const conversation = conversations.value.find(c => c.id === conversationId);
  if (conversation && conversation.messages.length === 0) {
    await loadConversationMessages(conversationId);
  }
  
  nextTick(() => {
    scrollToBottom();
  });
};

/**
 * 清除当前对话的所有消息
 */
const clearMessages = async () => {
  if (!currentConversationId.value) return;
  
  try {
    await ElMessageBox.confirm('确定要清除当前对话的所有消息吗？清除后消息将无法恢复。', '清除消息', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    await clearConversationMessages(currentConversationId.value);
    
    const conversation = conversations.value.find(c => c.id === currentConversationId.value);
    if (conversation) {
      conversation.messages = [];
      conversation.messages.push({
        role: 'assistant',
        content: '您好！我是 AI 股票分析助手，可以帮您分析股票、解答投资问题。有什么可以帮您的吗？',
        timestamp: Date.now()
      });
    }
    
    ElMessage.success('消息已清除');
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('清除消息失败:', error);
      ElMessage.error('清除消息失败，请稍后重试');
    }
  }
};

/**
 * 删除对话
 * @param conversationId - 要删除的对话ID
 */
const deleteConversation = async (conversationId: string) => {
  try {
    await ElMessageBox.confirm('确定要删除这个对话吗？删除后对话和所有消息将无法恢复。', '删除对话', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    await deleteConversationApi(conversationId);
    
    const index = conversations.value.findIndex(c => c.id === conversationId);
    if (index > -1) {
      conversations.value.splice(index, 1);
      
      if (currentConversationId.value === conversationId) {
        if (conversations.value.length > 0) {
          currentConversationId.value = conversations.value[0].id;
          await loadConversationMessages(conversations.value[0].id);
        } else {
          createNewConversation();
        }
      }
    }
    
    ElMessage.success('对话已删除');
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除对话失败:', error);
      ElMessage.error('删除对话失败，请稍后重试');
    }
  }
};

// ==================== 对话标题编辑 ====================

/**
 * 开始编辑对话标题
 * @param conversationId - 要编辑的对话ID
 */
const startEditTitle = (conversationId: string) => {
  editingConversationId.value = conversationId;
  const conversation = conversations.value.find(c => c.id === conversationId);
  if (conversation) {
    editingTitle.value = conversation.title;
  }
  nextTick(() => {
    if (titleInputRef.value) {
      titleInputRef.value.focus();
    }
  });
};

/**
 * 保存编辑后的对话标题
 */
const saveEditTitle = () => {
  if (editingConversationId.value) {
    const conversation = conversations.value.find(c => c.id === editingConversationId.value);
    if (conversation && editingTitle.value.trim()) {
      conversation.title = editingTitle.value.trim();
      conversation.updatedAt = Date.now();
      conversations.value.sort((a, b) => b.updatedAt - a.updatedAt);
    }
  }
  editingConversationId.value = null;
  editingTitle.value = '';
};

/**
 * 取消编辑对话标题
 */
const cancelEditTitle = () => {
  editingConversationId.value = null;
  editingTitle.value = '';
};

/**
 * 根据第一条用户消息更新对话标题
 * @param conversationId - 对话ID
 * @param firstUserMessage - 第一条用户消息内容
 */
const updateConversationTitle = (conversationId: string, firstUserMessage: string) => {
  const conversation = conversations.value.find(c => c.id === conversationId);
  if (conversation) {
    conversation.title = firstUserMessage.length > 20 
      ? firstUserMessage.substring(0, 20) + '...' 
      : firstUserMessage;
    conversation.updatedAt = Date.now();
    conversations.value.sort((a, b) => b.updatedAt - a.updatedAt);
  }
};

// ==================== 数据加载 ====================

/**
 * 加载对话列表
 * 从后端API获取用户的所有对话列表
 */
const loadConversations = async () => {
  try {
    const response = await getConversations();
    if (response.status === 'success' && response.data?.conversations) {
      conversations.value = response.data.conversations.map(conv => ({
        id: conv.id,
        title: conv.title,
        messages: [],
        createdAt: conv.createdAt,
        updatedAt: conv.updatedAt
      }));
      
      if (!currentConversationId.value && conversations.value.length > 0) {
        currentConversationId.value = conversations.value[0].id;
        await loadConversationMessages(currentConversationId.value);
      } else if (currentConversationId.value) {
        await loadConversationMessages(currentConversationId.value);
      }
    }
  } catch (error: any) {
    console.error('加载对话列表失败:', error);
  }
};

/**
 * 加载指定对话的消息
 * @param conversationId - 对话ID
 */
const loadConversationMessages = async (conversationId: string) => {
  try {
    const response = await getConversationMessages(conversationId);
    if (response.status === 'success' && response.data?.messages) {
      const conversation = conversations.value.find(c => c.id === conversationId);
      if (conversation) {
        conversation.messages = response.data.messages;
        nextTick(() => {
          scrollToBottom();
        });
      }
    }
  } catch (error: any) {
    console.error('加载对话消息失败:', error);
  }
};

// ==================== UI控制 ====================

/**
 * 切换聊天框显示/隐藏
 */
const toggleChat = async () => {
  isOpen.value = !isOpen.value;
  if (isOpen.value) {
    await loadConversations();
    
    if (conversations.value.length === 0) {
      createNewConversation();
    } else if (!currentConversationId.value) {
      currentConversationId.value = conversations.value[0].id;
      await loadConversationMessages(currentConversationId.value);
    }
    
    nextTick(() => {
      scrollToBottom();
      updateMainContentClass();
    });
  } else {
    updateMainContentClass();
  }
  emit('toggle', isOpen.value);
};

/**
 * 更新主内容区域的类名和宽度
 * 用于在聊天框打开时调整主内容区域布局
 */
const updateMainContentClass = () => {
  nextTick(() => {
    const mainEl = document.querySelector('.app-shell__main');
    const chatbotEl = document.querySelector('.ai-chatbot');
    if (mainEl) {
      if (isOpen.value) {
        mainEl.classList.add('chatbot-open');
        (mainEl as HTMLElement).style.setProperty('--chatbot-width', `${chatPanelWidth.value}px`);
      } else {
        mainEl.classList.remove('chatbot-open');
        (mainEl as HTMLElement).style.removeProperty('--chatbot-width');
      }
    }
    if (chatbotEl) {
      (chatbotEl as HTMLElement).style.setProperty('--chatbot-width', `${chatPanelWidth.value}px`);
    }
  });
};

// 监听宽度变化，更新主内容区域
watch(chatPanelWidth, () => {
  updateMainContentClass();
});

/**
 * 定义组件事件
 */
const emit = defineEmits<{
  /** 聊天框切换事件 */
  toggle: [isOpen: boolean];
}>();

// ==================== 面板大小调整 ====================

/**
 * 开始拖动调整面板宽度
 * @param e - 鼠标事件
 */
const handleResizeStart = (e: MouseEvent) => {
  e.preventDefault();
  isResizing.value = true;
  resizeStartX.value = e.clientX;
  resizeStartWidth.value = chatPanelWidth.value;
  
  document.addEventListener('mousemove', handleResizeMove);
  document.addEventListener('mouseup', handleResizeEnd);
  document.body.style.cursor = 'col-resize';
  document.body.style.userSelect = 'none';
};

/**
 * 拖动过程中调整面板宽度
 * @param e - 鼠标事件
 */
const handleResizeMove = (e: MouseEvent) => {
  if (!isResizing.value) return;
  
  const deltaX = resizeStartX.value - e.clientX;
  const newWidth = Math.max(300, Math.min(800, resizeStartWidth.value + deltaX));
  chatPanelWidth.value = newWidth;
  updateMainContentClass();
};

/**
 * 结束拖动调整
 */
const handleResizeEnd = () => {
  isResizing.value = false;
  document.removeEventListener('mousemove', handleResizeMove);
  document.removeEventListener('mouseup', handleResizeEnd);
  document.body.style.cursor = '';
  document.body.style.userSelect = '';
};

// ==================== 消息发送与接收 ====================

/**
 * 发送消息
 * 将用户消息发送到后端，并接收AI的流式回复
 */
const sendMessage = async () => {
  const message = inputMessage.value.trim();
  if (!message || isLoading.value) return;

  if (!currentConversationId.value) {
    createNewConversation();
  }

  const conversation = conversations.value.find(c => c.id === currentConversationId.value);
  if (!conversation) return;

  // 添加用户消息
  const userMessage: ChatMessage = {
    role: 'user',
    content: message,
    timestamp: Date.now()
  };
  conversation.messages.push(userMessage);
  
  // 如果是第一条用户消息，更新对话标题
  const userMessages = conversation.messages.filter(m => m.role === 'user');
  if (userMessages.length === 1) {
    updateConversationTitle(conversation.id, message);
  }
  
  inputMessage.value = '';
  
  await nextTick();
  scrollToBottom();

  // 创建助手消息占位符
  isLoading.value = true;
  const assistantMessage: ChatMessage = {
    role: 'assistant',
    content: '',
    timestamp: Date.now()
  };
  conversation.messages.push(assistantMessage);
  
  await nextTick();
  scrollToBottom();
  
  try {
    const history = conversation.messages.slice(0, -2).map(msg => ({
      role: msg.role,
      content: msg.content
    }));
    
    const modelInfo = availableModels.find(m => m.value === selectedModel.value) || availableModels[0];
    
    // 使用流式传输发送消息
    await sendChatMessage(
      {
        message,
        history,
        conversation_id: currentConversationId.value || undefined,
        enable_web_search: enableWebSearch.value,
        model: selectedModel.value,
        provider: modelInfo.providerKey
      },
      // onChunk: 接收每个数据块
      (chunk: string) => {
        assistantMessage.content += chunk;
        nextTick(() => {
          scrollToBottom(false);
        });
      },
      // onComplete: 传输完成
      (fullContent: string, conversationId?: string) => {
        assistantMessage.content = fullContent;
        if (conversationId && conversationId !== currentConversationId.value) {
          currentConversationId.value = conversationId;
          conversation.id = conversationId;
        }
        conversation.updatedAt = Date.now();
      },
      // onError: 错误处理
      (errorMsg: string) => {
        assistantMessage.content = `抱歉，发生了错误：${errorMsg}`;
        ElMessage.error('发送消息失败，请稍后重试');
      }
    );
  } catch (error: unknown) {
    console.error('发送消息失败:', error);
    const errorMessage = error as { message?: string };
    const errorContent = errorMessage?.message || '网络错误，请稍后重试';
    assistantMessage.content = `抱歉，发生了错误：${errorContent}`;
    ElMessage.error('发送消息失败，请稍后重试');
  } finally {
    isLoading.value = false;
    await nextTick();
    scrollToBottom();
  }
};

// ==================== 工具函数 ====================

/**
 * 滚动聊天内容区域到底部
 * @param smooth - 是否使用平滑滚动，默认为true
 */
const scrollToBottom = (smooth = true) => {
  if (chatBodyRef.value) {
    if (smooth) {
      chatBodyRef.value.scrollTo({
        top: chatBodyRef.value.scrollHeight,
        behavior: 'smooth'
      });
    } else {
      chatBodyRef.value.scrollTop = chatBodyRef.value.scrollHeight;
    }
  }
};

/**
 * HTML转义函数
 * 将特殊字符转换为HTML实体，防止XSS攻击
 * @param text - 原始文本
 * @returns 转义后的文本
 */
const escapeHtml = (text: string): string => {
  const map: Record<string, string> = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#039;'
  };
  return text.replace(/[&<>"']/g, (m) => map[m]);
};

/**
 * 格式化消息内容（完整Markdown支持）
 * 将Markdown格式的文本转换为HTML
 * 
 * 支持的Markdown语法：
 * - 代码块（```language\ncode\n```）
 * - 行内代码（`code`）
 * - 标题（# ## ### #### ##### ######）
 * - 粗体（**text** 或 __text__）
 * - 斜体（*text* 或 _text_）
 * - 删除线（~~text~~）
 * - 链接（[text](url)）
 * - 图片（![alt](url)）
 * - 引用（> text）
 * - 水平线（--- 或 ***）
 * - 无序列表（- 或 * 开头）
 * - 有序列表（数字. 开头）
 * - 表格（| 分隔的表格语法）
 * 
 * @param content - Markdown格式的消息内容
 * @returns 转换后的HTML字符串
 */
const formatMessage = (content: string) => {
  if (!content) return '';
  
  let html = content;
  
  // 处理代码块，使用占位符避免被其他规则影响
  const codeBlockPlaceholder = '___CODE_BLOCK_PLACEHOLDER___';
  const codeBlocks: string[] = [];
  html = html.replace(/```(\w+)?\n([\s\S]*?)```/g, (_match: string, lang: string | undefined, code: string) => {
    const language = lang || 'text';
    const placeholder = `${codeBlockPlaceholder}${codeBlocks.length}___`;
    codeBlocks.push(`<pre class="markdown-code-block"><code class="language-${language}">${escapeHtml(code.trim())}</code></pre>`);
    return placeholder;
  });
  
  // 行内代码
  html = html.replace(/`([^`\n]+)`/g, '<code class="markdown-inline-code">$1</code>');
  
  // 标题（1-6级）
  html = html.replace(/^###### (.*$)/gim, '<h6 class="markdown-h6">$1</h6>');
  html = html.replace(/^##### (.*$)/gim, '<h5 class="markdown-h5">$1</h5>');
  html = html.replace(/^#### (.*$)/gim, '<h4 class="markdown-h4">$1</h4>');
  html = html.replace(/^### (.*$)/gim, '<h3 class="markdown-h3">$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2 class="markdown-h2">$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1 class="markdown-h1">$1</h1>');
  
  // 粗体
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/__(.*?)__/g, '<strong>$1</strong>');
  
  // 斜体
  html = html.replace(/(?<!\*)\*(?!\*)([^*]+?)\*(?!\*)/g, '<em>$1</em>');
  html = html.replace(/(?<!_)_(?!_)([^_]+?)_(?!_)/g, '<em>$1</em>');
  
  // 删除线
  html = html.replace(/~~(.*?)~~/g, '<del>$1</del>');
  
  // 链接
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="markdown-link">$1</a>');
  
  // 图片
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" class="markdown-image" />');
  
  // 引用
  html = html.replace(/^>\s+(.+)$/gim, '<blockquote class="markdown-quote">$1</blockquote>');
  
  // 水平线
  html = html.replace(/^(\*{3,}|-{3,})$/gim, '<hr class="markdown-hr" />');
  
  // 无序列表处理
  const processUnorderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    
    lines.forEach((line: string) => {
      const listMatch = line.match(/^[\*\-\+]\s+(.+)$/);
      if (listMatch) {
        if (!inList) inList = true;
        listItems.push(`<li>${listMatch[1]}</li>`);
      } else {
        if (inList && listItems.length > 0) {
          result.push(`<ul class="markdown-list">${listItems.join('')}</ul>`);
          listItems = [];
          inList = false;
        }
        result.push(line);
      }
    });
    
    if (inList && listItems.length > 0) {
      result.push(`<ul class="markdown-list">${listItems.join('')}</ul>`);
    }
    
    return result.join('\n');
  };
  html = processUnorderedList(html);
  
  // 有序列表处理
  const processOrderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    
    lines.forEach((line: string) => {
      const listMatch = line.match(/^\d+\.\s+(.+)$/);
      if (listMatch) {
        if (!inList) inList = true;
        listItems.push(`<li>${listMatch[1]}</li>`);
      } else {
        if (inList && listItems.length > 0) {
          result.push(`<ol class="markdown-list">${listItems.join('')}</ol>`);
          listItems = [];
          inList = false;
        }
        result.push(line);
      }
    });
    
    if (inList && listItems.length > 0) {
      result.push(`<ol class="markdown-list">${listItems.join('')}</ol>`);
    }
    
    return result.join('\n');
  };
  html = processOrderedList(html);
  
  // 表格处理
  const tableRegex = /(\|.+\|(?:\n\|[:\-\s\|]+\|)?(?:\n\|.+\|)+)/g;
  html = html.replace(tableRegex, (match: string) => {
    const lines = match.trim().split('\n').filter((line: string) => line.trim());
    if (lines.length < 2) return match;
    
    const header = lines[0];
    const separator = lines[1];
    const rows = lines.slice(2);
    
    if (!separator.includes('-') && !separator.includes(':')) return match;
    
    const headerCells = header.split('|').filter((cell: string) => cell.trim()).map((cell: string) => cell.trim());
    let tableHtml = '<table class="markdown-table"><thead><tr>';
    headerCells.forEach((cell: string) => {
      tableHtml += `<th>${cell}</th>`;
    });
    tableHtml += '</tr></thead><tbody>';
    
    rows.forEach((row: string) => {
      const cells = row.split('|').filter((cell: string) => cell.trim()).map((cell: string) => cell.trim());
      tableHtml += '<tr>';
      cells.forEach((cell: string) => {
        tableHtml += `<td>${cell}</td>`;
      });
      tableHtml += '</tr>';
    });
    
    tableHtml += '</tbody></table>';
    return tableHtml;
  });
  
  // 段落处理
  const lines = html.split('\n');
  let processedLines: string[] = [];
  let currentParagraph: string[] = [];
  
  lines.forEach((line: string) => {
    const trimmed = line.trim();
    
    if (!trimmed) {
      if (currentParagraph.length > 0) {
        const paraText = currentParagraph.join(' ').trim();
        if (paraText && !paraText.match(/^<(h[1-6]|p|div|ul|ol|table|blockquote|hr|pre)/)) {
          processedLines.push(`<p class="markdown-paragraph">${paraText}</p>`);
        } else if (paraText) {
          processedLines.push(paraText);
        }
        currentParagraph = [];
      }
      return;
    }
    
    if (trimmed.match(/^<(h[1-6]|p|div|ul|ol|table|blockquote|hr|pre|code)/)) {
      if (currentParagraph.length > 0) {
        const paraText = currentParagraph.join(' ').trim();
        if (paraText) {
          processedLines.push(`<p class="markdown-paragraph">${paraText}</p>`);
        }
        currentParagraph = [];
      }
      processedLines.push(trimmed);
      return;
    }
    
    currentParagraph.push(trimmed);
  });
  
  if (currentParagraph.length > 0) {
    const paraText = currentParagraph.join(' ').trim();
    if (paraText && !paraText.match(/^<(h[1-6]|p|div|ul|ol|table|blockquote|hr|pre)/)) {
      processedLines.push(`<p class="markdown-paragraph">${paraText}</p>`);
    } else if (paraText) {
      processedLines.push(paraText);
    }
  }
  
  html = processedLines.join('\n');
  
  // 恢复代码块
  codeBlocks.forEach((codeBlock, index) => {
    html = html.replace(`${codeBlockPlaceholder}${index}___`, codeBlock);
  });
  
  return html;
};

/**
 * 格式化时间戳为时分格式
 * @param timestamp - 时间戳（毫秒）
 * @returns 格式化后的时间字符串（HH:MM）
 */
const formatTime = (timestamp: number) => {
  const date = new Date(timestamp);
  const hours = date.getHours().toString().padStart(2, '0');
  const minutes = date.getMinutes().toString().padStart(2, '0');
  return `${hours}:${minutes}`;
};

/**
 * 格式化对话时间为相对时间
 * @param timestamp - 时间戳（毫秒）
 * @returns 相对时间字符串（如：今天、昨天、3天前、1/15）
 */
const formatConversationTime = (timestamp: number) => {
  const date = new Date(timestamp);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const days = Math.floor(diff / (1000 * 60 * 60 * 24));
  
  if (days === 0) {
    return formatTime(timestamp);
  } else if (days === 1) {
    return '昨天';
  } else if (days < 7) {
    return `${days}天前`;
  } else {
    return `${date.getMonth() + 1}/${date.getDate()}`;
  }
};

// ==================== 监听器 ====================

// 监听消息数量变化，自动滚动到底部
watch(() => currentMessages.value.length, () => {
  nextTick(() => {
    scrollToBottom();
  });
});

// 监听最后一条消息内容变化（用于流式传输时实时滚动）
watch(() => {
  const messages = currentMessages.value;
  if (messages.length > 0) {
    const lastMessage = messages[messages.length - 1];
    return lastMessage ? `${lastMessage.role}-${lastMessage.content.length}` : '';
  }
  return '';
}, () => {
  nextTick(() => {
    scrollToBottom();
  });
}, { flush: 'post' });

// 监听对话切换，滚动到底部
watch(() => currentConversationId.value, () => {
  nextTick(() => {
    scrollToBottom();
  });
});
</script>

<style scoped lang="scss">
/**
 * AI聊天机器人组件样式
 * 
 * 包含以下主要样式区域：
 * - 主容器样式（.ai-chatbot）
 * - 聊天图标样式（.chat-icon）
 * - 聊天面板样式（.chat-panel）
 * - 头部样式（.chat-header）
 * - 对话列表样式（.conversation-list）
 * - 消息区域样式（.chat-body, .chat-message）
 * - 底部输入区域样式（.chat-footer）
 * - Markdown渲染样式
 * - 响应式适配样式
 */

// 主容器样式
.ai-chatbot {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 9999;
  pointer-events: none;
  transform: none !important;
  filter: none !important;
  perspective: none !important;
  transition: right 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  
  > * {
    pointer-events: auto;
  }
  
  // 聊天面板打开时的状态
  &.chatbot-open {
    right: calc(var(--chatbot-width, 420px) + 24px);
    transition: right 0.2s ease;
    
    @media (max-width: 768px) {
      right: 24px;
    }
  }
}

// 全局样式：当chatbot打开时，影响主内容区域的宽度
:global(.app-shell__main.chatbot-open) {
  margin-right: var(--chatbot-width, 420px);
  transition: margin-right 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  
  @media (max-width: 768px) {
    margin-right: 0;
  }
}

// 聊天图标样式
.chat-icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--el-color-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  color: white;
  position: relative;
  z-index: 2001;

  &:hover {
    transform: scale(1.05);
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
    background: var(--el-color-primary-light-3);
  }

  &:active {
    transform: scale(0.95);
  }

  // 面板打开时的状态
  &--active {
    background: var(--el-color-danger);
    
    &:hover {
      background: var(--el-color-danger-light-3);
    }
  }
}

// 聊天面板样式
.chat-panel {
  position: fixed;
  top: 0;
  right: 0;
  width: 420px;
  max-width: calc(100vw - 48px);
  height: 100vh;
  max-height: 100vh;
  background: var(--el-bg-color);
  box-shadow: -4px 0 24px rgba(0, 0, 0, 0.12);
  display: flex;
  flex-direction: column;
  z-index: 2000;
  border-left: 1px solid var(--el-border-color-lighter);
  overflow: hidden;
  transition: width 0.2s ease;
  
  // 宽度调整手柄
  &__resizer {
    position: absolute;
    left: 0;
    top: 0;
    width: 8px;
    height: 100%;
    cursor: col-resize;
    background: linear-gradient(
      to right,
      rgba(102, 126, 234, 0.06) 0%,
      rgba(102, 126, 234, 0.03) 50%,
      transparent 100%
    );
    z-index: 10;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    border-left: 1px solid rgba(102, 126, 234, 0.1);
    
    // 拖动手柄图标（三个圆点）
    &::before {
      content: '';
      position: absolute;
      left: 50%;
      top: 50%;
      transform: translate(-50%, -50%);
      width: 3px;
      height: 3px;
      background: rgba(102, 126, 234, 0.4);
      border-radius: 50%;
      box-shadow: 
        0 -6px 0 rgba(102, 126, 234, 0.4),
        0 6px 0 rgba(102, 126, 234, 0.4);
      opacity: 0.6;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    // 装饰性渐变线条
    &::after {
      content: '';
      position: absolute;
      left: 50%;
      top: 50%;
      transform: translate(-50%, -50%);
      width: 1px;
      height: 40px;
      background: linear-gradient(
        to bottom,
        transparent 0%,
        rgba(102, 126, 234, 0.2) 20%,
        rgba(102, 126, 234, 0.3) 50%,
        rgba(102, 126, 234, 0.2) 80%,
        transparent 100%
      );
      border-radius: 0.5px;
      opacity: 0;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    // 悬停状态
    &:hover {
      background: linear-gradient(
        to right,
        rgba(102, 126, 234, 0.15) 0%,
        rgba(102, 126, 234, 0.1) 50%,
        rgba(102, 126, 234, 0.05) 100%
      );
      border-left-color: var(--el-color-primary);
      width: 10px;
      box-shadow: 
        2px 0 12px rgba(102, 126, 234, 0.2),
        inset 0 0 20px rgba(102, 126, 234, 0.05);
      
      &::before {
        opacity: 1;
        background: var(--el-color-primary);
        box-shadow: 
          0 -8px 0 var(--el-color-primary),
          0 8px 0 var(--el-color-primary);
        width: 4px;
        height: 4px;
        transform: translate(-50%, -50%) scale(1.1);
      }
      
      &::after {
        opacity: 1;
        background: linear-gradient(
          to bottom,
          transparent 0%,
          rgba(102, 126, 234, 0.4) 20%,
          var(--el-color-primary) 50%,
          rgba(102, 126, 234, 0.4) 80%,
          transparent 100%
        );
        height: 50px;
        width: 2px;
      }
    }
    
    // 拖动状态
    &:active {
      background: linear-gradient(
        to right,
        rgba(102, 126, 234, 0.25) 0%,
        rgba(102, 126, 234, 0.18) 50%,
        rgba(102, 126, 234, 0.1) 100%
      );
      border-left-color: var(--el-color-primary);
      width: 10px;
      box-shadow: 
        3px 0 16px rgba(102, 126, 234, 0.35),
        inset 0 0 30px rgba(102, 126, 234, 0.1);
      
      &::before {
        opacity: 1;
        background: var(--el-color-primary);
        box-shadow: 
          0 -10px 0 var(--el-color-primary),
          0 10px 0 var(--el-color-primary);
        width: 5px;
        height: 5px;
        transform: translate(-50%, -50%) scale(1.3);
      }
      
      &::after {
        opacity: 1;
        background: linear-gradient(
          to bottom,
          transparent 0%,
          rgba(102, 126, 234, 0.5) 20%,
          var(--el-color-primary) 50%,
          rgba(102, 126, 234, 0.5) 80%,
          transparent 100%
        );
        height: 60px;
        width: 2.5px;
      }
    }
  }
}

// 头部样式
.chat-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(135deg, #667eea, #764ba2) !important;
  color: white;

  &__left {
    display: flex;
    align-items: center;
    gap: 8px;
    flex: 1;
  }

  &__right {
    display: flex;
    align-items: center;
    gap: 4px;
  }

  &__menu,
  &__new,
  &__close,
  &__clear {
    color: white;
    border: none;
    
    &:hover {
      background: var(--el-fill-color-light);
      color: var(--el-text-color-primary);
    }
  }

  &__clear {
    &:hover {
      background: var(--el-color-danger-light-9);
      color: var(--el-color-danger);
    }
  }

  &__title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 600;
    font-size: 16px;
    flex: 1;
    color: white;
  }
}

// 修改 chatbot 中所有 text 类型按钮的 hover 文字颜色
.ai-chatbot {
  :deep(.el-button.is-text:not(.is-disabled):hover) {
    color: #000000 !important;
  }
}

// 对话列表样式
.conversation-list {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: var(--el-bg-color);
  z-index: 10;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--el-border-color-lighter);

  &__header {
    padding: 16px 20px;
    border-bottom: 1px solid var(--el-border-color-lighter);
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--el-fill-color-light);
    font-weight: 600;
  }

  &__content {
    flex: 1;
    overflow-y: auto;
    padding: 8px 0;
  }

  &__empty {
    padding: 40px 20px;
    text-align: center;
    color: var(--el-text-color-secondary);
    font-size: var(--el-font-size-small);
  }
}

// 对话项样式
.conversation-item {
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  transition: background-color 0.2s;
  border-left: 3px solid transparent;

  &:hover {
    background: var(--el-fill-color-light);
    
    .conversation-item__delete,
    .conversation-item__edit {
      opacity: 1;
    }
  }

  // 当前激活的对话
  &--active {
    background: var(--el-color-primary-light-9);
    border-left-color: var(--el-color-primary);
  }

  &__content {
    flex: 1;
    min-width: 0;
  }

  &__title {
    font-size: var(--el-font-size-base);
    color: var(--el-text-color-primary);
    margin-bottom: 4px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    display: flex;
    align-items: center;
    gap: 8px;
    
    &:hover {
      color: var(--el-color-primary);
    }
  }

  &__title-edit {
    margin-bottom: 4px;
    width: 100%;
  }

  &__time {
    font-size: var(--el-font-size-extra-small);
    color: var(--el-text-color-secondary);
  }

  &__edit {
    opacity: 0;
    transition: opacity 0.2s;
    color: var(--el-color-primary-light-3);
    background: rgba(96, 125, 139, 0.1);
    font-size: 12px;
    padding: 2px 4px;
  }

  &__delete {
    opacity: 0;
    transition: opacity 0.2s;
    color: var(--el-color-danger);
    
    &:hover {
      color: var(--el-color-danger);
    }
  }
}

// 聊天内容区域样式
.chat-body {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 20px;
  background: var(--el-bg-color-page);
  min-height: 0;
  
  // 自定义滚动条样式
  &::-webkit-scrollbar {
    width: 6px;
  }
  
  &::-webkit-scrollbar-track {
    background: var(--el-fill-color-lighter);
    border-radius: 3px;
  }
  
  &::-webkit-scrollbar-thumb {
    background: var(--el-border-color);
    border-radius: 3px;
    
    &:hover {
      background: var(--el-border-color-darker);
    }
  }
}

// 消息气泡样式
.chat-message {
  display: flex;
  margin-bottom: 16px;
  gap: 12px;
  animation: fadeIn 0.3s ease-in;

  // 用户消息样式
  &--user {
    flex-direction: row-reverse;

    .chat-message__content {
      background: var(--el-color-primary);
      color: white;
      border: none;
    }
    
    .chat-message__avatar {
      background: var(--el-color-primary-light-5);
      color: var(--el-color-primary);
    }
    
    .chat-message__time {
      color: rgba(255, 255, 255, 0.8);
    }

    // 用户消息中的 markdown 样式（白色文字）
    .chat-message__text {
      :deep(.markdown-paragraph),
      :deep(.markdown-h1),
      :deep(.markdown-h2),
      :deep(.markdown-h3),
      :deep(.markdown-h4),
      :deep(.markdown-h5),
      :deep(.markdown-h6),
      :deep(strong) {
        color: rgba(255, 255, 255, 0.95);
      }

      :deep(.markdown-inline-code) {
        background: rgba(255, 255, 255, 0.2);
        color: rgba(255, 255, 255, 0.95);
      }

      :deep(.markdown-code-block) {
        background: rgba(0, 0, 0, 0.2);
        border-color: rgba(255, 255, 255, 0.3);

        code {
          color: rgba(255, 255, 255, 0.95);
        }
      }

      :deep(.markdown-link) {
        color: rgba(255, 255, 255, 0.9);
        border-bottom-color: rgba(255, 255, 255, 0.5);

        &:hover {
          color: white;
          border-bottom-color: white;
        }
      }
    }
  }

  // AI助手消息样式
  &--assistant {
    .chat-message__content {
      background: var(--el-bg-color);
      color: var(--el-text-color-primary);
      border: 1px solid var(--el-border-color-lighter);
    }
    
    .chat-message__avatar {
      background: var(--el-color-info-light-9);
      color: var(--el-color-info);
    }
  }

  &__avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    font-size: 18px;
  }

  &__content {
    max-width: 75%;
    min-width: 80px;
    padding: 12px 16px;
    border-radius: var(--el-border-radius-base);
    word-wrap: break-word;
    word-break: break-word;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    position: relative;
  }

  &__text {
    line-height: 1.7;
    font-size: var(--el-font-size-base);
    white-space: pre-wrap;
    word-wrap: break-word;
    word-break: break-word;

    // Markdown 样式
    :deep(.markdown-paragraph) {
      margin: 0.75rem 0;
      line-height: 1.7;
    }

    :deep(.markdown-h1) {
      font-size: 1.5rem;
      font-weight: 600;
      margin: 1rem 0 0.75rem 0;
      padding-bottom: 0.5rem;
      border-bottom: 2px solid var(--el-border-color-lighter);
    }

    :deep(.markdown-h2) {
      font-size: 1.3rem;
      font-weight: 600;
      margin: 1rem 0 0.5rem 0;
    }

    :deep(.markdown-h3) {
      font-size: 1.1rem;
      font-weight: 600;
      margin: 0.75rem 0 0.5rem 0;
    }

    :deep(.markdown-h4),
    :deep(.markdown-h5),
    :deep(.markdown-h6) {
      font-size: 1rem;
      font-weight: 600;
      margin: 0.5rem 0;
    }

    :deep(strong) {
      font-weight: 600;
      color: var(--el-text-color-primary);
    }

    :deep(em) {
      font-style: italic;
    }

    :deep(del) {
      text-decoration: line-through;
      opacity: 0.7;
    }

    // 行内代码样式
    :deep(.markdown-inline-code) {
      background: var(--el-fill-color-light);
      padding: 2px 6px;
      border-radius: 4px;
      font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
      font-size: 0.9em;
      color: var(--el-color-primary);
      font-weight: 500;
    }

    // 代码块样式
    :deep(.markdown-code-block) {
      background: #f5f7fa;
      border: 1px solid var(--el-border-color-lighter);
      border-radius: 6px;
      padding: 12px;
      margin: 1rem 0;
      overflow-x: auto;
      font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
      font-size: 0.9rem;
      line-height: 1.6;

      code {
        background: transparent;
        padding: 0;
        border-radius: 0;
        color: var(--el-text-color-primary);
        display: block;
        white-space: pre;
      }
    }

    // 列表样式
    :deep(.markdown-list) {
      margin: 0.75rem 0;
      padding-left: 1.5rem;

      li {
        margin: 0.25rem 0;
        line-height: 1.6;
      }
    }

    // 引用样式
    :deep(.markdown-quote) {
      border-left: 3px solid var(--el-color-primary);
      padding-left: 1rem;
      margin: 0.75rem 0;
      color: var(--el-text-color-secondary);
      font-style: italic;
      background: var(--el-fill-color-lighter);
      padding: 0.75rem 1rem;
      border-radius: 4px;
    }

    // 水平线样式
    :deep(.markdown-hr) {
      border: none;
      border-top: 1px solid var(--el-border-color-lighter);
      margin: 1rem 0;
    }

    // 链接样式
    :deep(.markdown-link) {
      color: var(--el-color-primary);
      text-decoration: none;
      border-bottom: 1px solid transparent;
      transition: all 0.2s;

      &:hover {
        border-bottom-color: var(--el-color-primary);
        text-decoration: underline;
      }
    }

    // 图片样式
    :deep(.markdown