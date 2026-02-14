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
import { ref, nextTick, watch, computed, onUnmounted } from 'vue';
import { ChatDotRound, Close, User, Service, Loading, Plus, Document, Delete, Edit } from '@element-plus/icons-vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { sendChatMessage, getConversations, getConversationMessages, clearConversationMessages, deleteConversation as deleteConversationApi } from '@/api/modules/chatbot';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: number;
}

interface Conversation {
  id: string;
  title: string;
  messages: ChatMessage[];
  createdAt: number;
  updatedAt: number;
}

const isOpen = ref(false);
const inputMessage = ref('');
const isLoading = ref(false);
const chatBodyRef = ref<HTMLElement | null>(null);
const showConversationList = ref(false);
const editingConversationId = ref<string | null>(null);
const editingTitle = ref('');
const titleInputRef = ref<InstanceType<any> | null>(null);
const enableWebSearch = ref(false); // 网络搜索开关
const chatPanelWidth = ref(420); // 聊天面板宽度，默认420px
const isResizing = ref(false); // 是否正在调整大小
const resizeStartX = ref(0); // 开始调整时的X坐标
const resizeStartWidth = ref(420); // 开始调整时的宽度

// 可用模型列表
interface ModelOption {
  label: string;
  value: string;
  provider: string;
  providerKey: string; // 后端使用的提供商键名
}

const availableModels: ModelOption[] = [
  { label: 'DeepSeek Chat', value: 'deepseek-chat', provider: 'DeepSeek', providerKey: 'deepseek' },
  { label: 'DeepSeek Coder', value: 'deepseek-coder', provider: 'DeepSeek', providerKey: 'deepseek' },
  { label: 'Qwen Turbo', value: 'qwen-turbo', provider: 'DashScope', providerKey: 'dashscope' },
  { label: 'Qwen Plus', value: 'qwen-plus', provider: 'DashScope', providerKey: 'dashscope' },
  { label: 'Qwen Max', value: 'qwen-max', provider: 'DashScope', providerKey: 'dashscope' },
  { label: 'Claude 3 Haiku', value: 'claude-3-haiku-20240307', provider: 'Anthropic', providerKey: 'anthropic' },
  { label: 'Qwen 3 (Ollama)', value: 'qwen3:30b', provider: 'Ollama', providerKey: 'ollama' },
];

const selectedModel = ref('deepseek-chat'); // 默认模型

// 键盘快捷键处理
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
  // Shift + Enter：换行（默认行为，不需要处理）
};

// 全局键盘快捷键（当聊天框打开时）
const handleGlobalKeyDown = (event: KeyboardEvent) => {
  // Escape：关闭聊天框
  if (event.key === 'Escape' && isOpen.value && !isLoading.value) {
    // 只有在输入框没有焦点时才关闭，避免误操作
    const activeElement = document.activeElement;
    if (!activeElement || activeElement.tagName !== 'TEXTAREA') {
      toggleChat();
    }
  }
};

// 监听全局键盘事件
watch(isOpen, (newVal) => {
  if (newVal) {
    document.addEventListener('keydown', handleGlobalKeyDown);
  } else {
    document.removeEventListener('keydown', handleGlobalKeyDown);
  }
});

// 组件卸载时移除监听
onUnmounted(() => {
  document.removeEventListener('keydown', handleGlobalKeyDown);
  // 清理拖动事件监听
  document.removeEventListener('mousemove', handleResizeMove);
  document.removeEventListener('mouseup', handleResizeEnd);
});

// 对话管理
const conversations = ref<Conversation[]>([]);
const currentConversationId = ref<string | null>(null);

// 当前对话的消息
const currentMessages = computed(() => {
  if (!currentConversationId.value) return [];
  const conversation = conversations.value.find(c => c.id === currentConversationId.value);
  return conversation?.messages || [];
});

// 当前对话的标题
const currentConversationTitle = computed(() => {
  if (!currentConversationId.value) return 'AI 助手';
  const conversation = conversations.value.find(c => c.id === currentConversationId.value);
  return conversation?.title || 'AI 助手';
});

// 创建新对话
const createNewConversation = () => {
  const newId = `conv_${Date.now()}`;
  // 为默认对话标题添加序号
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

// 切换对话
const switchConversation = async (conversationId: string) => {
  currentConversationId.value = conversationId;
  showConversationList.value = false;
  
  // 加载该对话的消息（如果还没有加载）
  const conversation = conversations.value.find(c => c.id === conversationId);
  if (conversation && conversation.messages.length === 0) {
    await loadConversationMessages(conversationId);
  }
  
  nextTick(() => {
    scrollToBottom();
  });
};

// 清除当前对话的消息
const clearMessages = async () => {
  if (!currentConversationId.value) return;
  
  try {
    await ElMessageBox.confirm('确定要清除当前对话的所有消息吗？清除后消息将无法恢复。', '清除消息', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    await clearConversationMessages(currentConversationId.value);
    
    // 清除前端消息列表
    const conversation = conversations.value.find(c => c.id === currentConversationId.value);
    if (conversation) {
      conversation.messages = [];
      // 添加一条欢迎消息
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

// 删除对话
const deleteConversation = async (conversationId: string) => {
  try {
    await ElMessageBox.confirm('确定要删除这个对话吗？删除后对话和所有消息将无法恢复。', '删除对话', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    // 调用后端 API 删除对话
    await deleteConversationApi(conversationId);
    
    const index = conversations.value.findIndex(c => c.id === conversationId);
    if (index > -1) {
      conversations.value.splice(index, 1);
      
      // 如果删除的是当前对话，切换到其他对话或创建新对话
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

// 开始编辑对话标题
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

// 保存编辑后的对话标题
const saveEditTitle = () => {
  if (editingConversationId.value) {
    const conversation = conversations.value.find(c => c.id === editingConversationId.value);
    if (conversation && editingTitle.value.trim()) {
      conversation.title = editingTitle.value.trim();
      conversation.updatedAt = Date.now();
      // 按更新时间排序
      conversations.value.sort((a, b) => b.updatedAt - a.updatedAt);
    }
  }
  editingConversationId.value = null;
  editingTitle.value = '';
};

// 取消编辑对话标题
const cancelEditTitle = () => {
  editingConversationId.value = null;
  editingTitle.value = '';
};

// 更新对话标题（根据第一条用户消息）
const updateConversationTitle = (conversationId: string, firstUserMessage: string) => {
  const conversation = conversations.value.find(c => c.id === conversationId);
  if (conversation) {
    conversation.title = firstUserMessage.length > 20 
      ? firstUserMessage.substring(0, 20) + '...' 
      : firstUserMessage;
    conversation.updatedAt = Date.now();
    // 按更新时间排序
    conversations.value.sort((a, b) => b.updatedAt - a.updatedAt);
  }
};

// 加载对话列表
const loadConversations = async () => {
  try {
    const response = await getConversations();
    if (response.status === 'success' && response.data?.conversations) {
      // 转换为本地格式
      conversations.value = response.data.conversations.map(conv => ({
        id: conv.id,
        title: conv.title,
        messages: [], // 消息稍后单独加载
        createdAt: conv.createdAt,
        updatedAt: conv.updatedAt
      }));
      
      // 如果没有当前对话ID，使用最新的对话
      if (!currentConversationId.value && conversations.value.length > 0) {
        currentConversationId.value = conversations.value[0].id;
        // 加载当前对话的消息
        await loadConversationMessages(currentConversationId.value);
      } else if (currentConversationId.value) {
        // 加载当前对话的消息
        await loadConversationMessages(currentConversationId.value);
      }
    }
  } catch (error: any) {
    console.error('加载对话列表失败:', error);
    // 失败时不影响使用，可以创建新对话
  }
};

// 加载对话消息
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

// 切换聊天框显示/隐藏
const toggleChat = async () => {
  isOpen.value = !isOpen.value;
  if (isOpen.value) {
    // 加载对话列表
    await loadConversations();
    
    // 如果没有对话，创建新对话
    if (conversations.value.length === 0) {
      createNewConversation();
    } else if (!currentConversationId.value) {
      currentConversationId.value = conversations.value[0].id;
      await loadConversationMessages(currentConversationId.value);
    }
    
    nextTick(() => {
      scrollToBottom();
      // 添加类名到主内容区域
      updateMainContentClass();
    });
  } else {
    // 移除类名
    updateMainContentClass();
  }
  // 通知父组件状态变化
  emit('toggle', isOpen.value);
};

// 更新主内容区域的类名和宽度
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
    // 同时更新聊天机器人容器的CSS变量
    if (chatbotEl) {
      (chatbotEl as HTMLElement).style.setProperty('--chatbot-width', `${chatPanelWidth.value}px`);
    }
  });
};

// 处理拖动调整宽度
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

const handleResizeMove = (e: MouseEvent) => {
  if (!isResizing.value) return;
  
  const deltaX = resizeStartX.value - e.clientX; // 向右拖动时deltaX为正
  const newWidth = Math.max(300, Math.min(800, resizeStartWidth.value + deltaX)); // 限制在300-800px之间
  chatPanelWidth.value = newWidth;
  updateMainContentClass();
};

const handleResizeEnd = () => {
  isResizing.value = false;
  document.removeEventListener('mousemove', handleResizeMove);
  document.removeEventListener('mouseup', handleResizeEnd);
  document.body.style.cursor = '';
  document.body.style.userSelect = '';
};

// 监听宽度变化，更新主内容区域
watch(chatPanelWidth, () => {
  updateMainContentClass();
});

// 定义 emit
const emit = defineEmits<{
  toggle: [isOpen: boolean];
}>();

// 发送消息
const sendMessage = async () => {
  const message = inputMessage.value.trim();
  if (!message || isLoading.value) return;

  // 确保有当前对话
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
  
  // 滚动到底部
  await nextTick();
  scrollToBottom();

  // 发送到后端（流式传输）
  isLoading.value = true;
  
  // 创建助手消息占位符
  const assistantMessage: ChatMessage = {
    role: 'assistant',
    content: '',
    timestamp: Date.now()
  };
  conversation.messages.push(assistantMessage);
  
  // 滚动到底部
  await nextTick();
  scrollToBottom();
  
  try {
    const history = conversation.messages.slice(0, -2).map(msg => ({
      role: msg.role,
      content: msg.content
    }));
    
    // 解析模型和提供商
    const modelInfo = availableModels.find(m => m.value === selectedModel.value) || availableModels[0];
    
    // 使用流式传输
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
        // 实时滚动到底部（使用立即滚动，避免平滑滚动在快速更新时的延迟）
        nextTick(() => {
          scrollToBottom(false);
        });
      },
      // onComplete: 传输完成
      (fullContent: string, conversationId?: string) => {
        assistantMessage.content = fullContent;
        // 更新对话ID（如果是新对话）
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

// 滚动到底部（使用平滑滚动）
const scrollToBottom = (smooth = true) => {
  if (chatBodyRef.value) {
    if (smooth) {
      // 使用平滑滚动
      chatBodyRef.value.scrollTo({
        top: chatBodyRef.value.scrollHeight,
        behavior: 'smooth'
      });
    } else {
      // 立即滚动（用于快速更新）
      chatBodyRef.value.scrollTop = chatBodyRef.value.scrollHeight;
    }
  }
};

// HTML 转义函数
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

// 格式化消息内容（完整 Markdown 支持）
const formatMessage = (content: string) => {
  if (!content) return '';
  
  let html = content;
  
  // 先处理代码块（```code``` 或 ```language\ncode\n```），避免被其他规则影响
  const codeBlockPlaceholder = '___CODE_BLOCK_PLACEHOLDER___';
  const codeBlocks: string[] = [];
  html = html.replace(/```(\w+)?\n([\s\S]*?)```/g, (_match: string, lang: string | undefined, code: string) => {
    const language = lang || 'text';
    const placeholder = `${codeBlockPlaceholder}${codeBlocks.length}___`;
    codeBlocks.push(`<pre class="markdown-code-block"><code class="language-${language}">${escapeHtml(code.trim())}</code></pre>`);
    return placeholder;
  });
  
  // 行内代码（`code`），但要排除代码块中的内容
  html = html.replace(/`([^`\n]+)`/g, '<code class="markdown-inline-code">$1</code>');
  
  // 标题（支持 1-6 级）
  html = html.replace(/^###### (.*$)/gim, '<h6 class="markdown-h6">$1</h6>');
  html = html.replace(/^##### (.*$)/gim, '<h5 class="markdown-h5">$1</h5>');
  html = html.replace(/^#### (.*$)/gim, '<h4 class="markdown-h4">$1</h4>');
  html = html.replace(/^### (.*$)/gim, '<h3 class="markdown-h3">$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2 class="markdown-h2">$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1 class="markdown-h1">$1</h1>');
  
  // 粗体（**text** 或 __text__）
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/__(.*?)__/g, '<strong>$1</strong>');
  
  // 斜体（*text* 或 _text_），但要避免与粗体冲突
  html = html.replace(/(?<!\*)\*(?!\*)([^*]+?)\*(?!\*)/g, '<em>$1</em>');
  html = html.replace(/(?<!_)_(?!_)([^_]+?)_(?!_)/g, '<em>$1</em>');
  
  // 删除线（~~text~~）
  html = html.replace(/~~(.*?)~~/g, '<del>$1</del>');
  
  // 链接（[text](url)）
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="markdown-link">$1</a>');
  
  // 图片（![alt](url)）
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" class="markdown-image" />');
  
  // 引用（> text，支持多行）
  html = html.replace(/^>\s+(.+)$/gim, '<blockquote class="markdown-quote">$1</blockquote>');
  
  // 水平线（--- 或 ***）
  html = html.replace(/^(\*{3,}|-{3,})$/gim, '<hr class="markdown-hr" />');
  
  // 无序列表（- 或 * 开头）
  const processUnorderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    
    lines.forEach((line: string) => {
      const listMatch = line.match(/^[\*\-\+]\s+(.+)$/);
      if (listMatch) {
        if (!inList) {
          inList = true;
        }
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
  
  // 有序列表（数字. 开头）
  const processOrderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    
    lines.forEach((line: string) => {
      const listMatch = line.match(/^\d+\.\s+(.+)$/);
      if (listMatch) {
        if (!inList) {
          inList = true;
        }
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
  
  // 段落处理（两个换行分隔段落）
  const lines = html.split('\n');
  let processedLines: string[] = [];
  let currentParagraph: string[] = [];
  
  lines.forEach((line: string) => {
    const trimmed = line.trim();
    
    // 如果是空行，结束当前段落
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
    
    // 如果已经是 HTML 标签，直接添加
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
    
    // 否则添加到当前段落
    currentParagraph.push(trimmed);
  });
  
  // 处理最后一个段落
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

// 格式化时间
const formatTime = (timestamp: number) => {
  const date = new Date(timestamp);
  const hours = date.getHours().toString().padStart(2, '0');
  const minutes = date.getMinutes().toString().padStart(2, '0');
  return `${hours}:${minutes}`;
};

// 格式化对话时间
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

// 监听消息变化，自动滚动
watch(() => currentMessages.value.length, () => {
  nextTick(() => {
    scrollToBottom();
  });
});

// 监听最后一条消息的内容变化（用于流式传输时实时滚动）
watch(() => {
  const messages = currentMessages.value;
  if (messages.length > 0) {
    const lastMessage = messages[messages.length - 1];
    // 返回最后一条消息的内容和长度，用于触发滚动
    return lastMessage ? `${lastMessage.role}-${lastMessage.content.length}` : '';
  }
  return '';
}, () => {
  // 当消息内容更新时，自动滚动到底部
  nextTick(() => {
    scrollToBottom();
  });
}, { flush: 'post' }); // 使用 post 确保在 DOM 更新后执行

// 监听对话切换
watch(() => currentConversationId.value, () => {
  nextTick(() => {
    scrollToBottom();
  });
});
</script>

<style scoped lang="scss">
.ai-chatbot {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 9999; // 提高 z-index 确保在所有内容之上
  pointer-events: none; // 允许点击穿透，但子元素可以接收事件
  transform: none !important; // 确保不受父元素 transform 影响
  filter: none !important; // 确保不受父元素 filter 影响
  perspective: none !important; // 确保不受父元素 perspective 影响
  transition: right 0.3s cubic-bezier(0.4, 0, 0.2, 1); // 添加过渡效果
  
  > * {
    pointer-events: auto; // 恢复子元素的点击事件
  }
  
  &.chatbot-open {
    right: calc(var(--chatbot-width, 420px) + 24px); // 当聊天面板打开时，向右移动（面板宽度 + 24px边距）
    transition: right 0.2s ease; // 添加过渡效果，使图标位置平滑变化
    
    @media (max-width: 768px) {
      right: 24px; // 小屏幕上保持在右侧
    }
  }
}

// 全局样式：当chatbot打开时，只影响中间内容区域的宽度
:global(.app-shell__main.chatbot-open) {
  margin-right: var(--chatbot-width, 420px);
  transition: margin-right 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  
  @media (max-width: 768px) {
    margin-right: 0;
  }
}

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

  &--active {
    background: var(--el-color-danger);
    
    &:hover {
      background: var(--el-color-danger-light-3);
    }
  }
}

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
    
    // 添加拖动手柄图标（三个圆点）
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
    
    // 添加装饰性渐变线条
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

// 修改 chatbot 中所有 text 类型按钮的 hover 文字颜色为黑色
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
    
    .conversation-item__delete {
      opacity: 1;
    }
    
    .conversation-item__edit {
      opacity: 1;
    }
  }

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

.chat-body {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 20px;
  background: var(--el-bg-color-page);
  min-height: 0; // 确保 flex 子元素可以正确收缩
  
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

.chat-message {
  display: flex;
  margin-bottom: 16px;
  gap: 12px;
  animation: fadeIn 0.3s ease-in;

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
    white-space: pre-wrap; // 保留换行和空格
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

    :deep(.markdown-inline-code) {
      background: var(--el-fill-color-light);
      padding: 2px 6px;
      border-radius: 4px;
      font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
      font-size: 0.9em;
      color: var(--el-color-primary);
      font-weight: 500;
    }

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

    :deep(.markdown-list) {
      margin: 0.75rem 0;
      padding-left: 1.5rem;

      li {
        margin: 0.25rem 0;
        line-height: 1.6;
      }
    }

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

    :deep(.markdown-hr) {
      border: none;
      border-top: 1px solid var(--el-border-color-lighter);
      margin: 1rem 0;
    }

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

    :deep(.markdown-image) {
      max-width: 100%;
      height: auto;
      border-radius: 4px;
      margin: 0.75rem 0;
    }

    :deep(.markdown-table) {
      width: 100%;
      border-collapse: collapse;
      margin: 1rem 0;
      font-size: 0.9rem;

      th,
      td {
        border: 1px solid var(--el-border-color-lighter);
        padding: 8px 12px;
        text-align: left;
      }

      th {
        background: var(--el-fill-color-light);
        font-weight: 600;
      }

      tr:nth-child(even) {
        background: var(--el-fill-color-lighter);
      }
    }

    // 兼容旧代码样式
    :deep(code) {
      background: var(--el-fill-color-light);
      padding: 2px 6px;
      border-radius: var(--el-border-radius-small);
      font-family: 'Courier New', monospace;
      font-size: var(--el-font-size-small);
      display: inline-block;
    }
  }

  &__time {
    margin-top: 8px;
    font-size: var(--el-font-size-extra-small);
    opacity: 0.7;
    line-height: 1.2;
  }
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.chat-footer {
  padding: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
  background: var(--el-bg-color);
  flex-shrink: 0; // 防止被压缩
}

.chat-input-wrapper {
  margin-bottom: 6px;
  
  :deep(.el-textarea__inner) {
    border-radius: var(--el-border-radius-base);
    font-size: var(--el-font-size-base);
    resize: none;
    line-height: 1.5;
  }
  
  :deep(.el-textarea) {
    width: 100%;
  }
}

.chat-footer-options {
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.chat-model-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: var(--el-font-size-small);
  color: var(--el-text-color-secondary);
  padding: 6px 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
  transition: all 0.2s;
  
  &:hover {
    background: var(--el-fill-color-light);
    border-color: var(--el-border-color);
  }
  
  .chat-option-label {
    font-weight: 500;
    white-space: nowrap;
    color: var(--el-text-color-regular);
  }
  
  :deep(.el-select) {
    flex: 1;
    min-width: 0;
    
    .el-input__inner {
      font-size: var(--el-font-size-small);
      background: var(--el-bg-color);
      border: 1px solid var(--el-border-color-lighter);
      border-radius: 6px;
      transition: all 0.2s;
      
      &:hover {
        border-color: var(--el-border-color);
      }
      
      &:focus {
        border-color: var(--el-color-primary);
        box-shadow: 0 0 0 2px var(--el-color-primary-light-9);
      }
    }
    
    .el-input__wrapper {
      box-shadow: none;
      
      &.is-focus {
        box-shadow: 0 0 0 1px var(--el-color-primary) inset;
      }
    }
  }
  
  :deep(.el-select__tags) {
    max-width: 100%;
  }
}

.chat-web-search-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: var(--el-font-size-small);
  color: var(--el-text-color-secondary);
  
  :deep(.el-switch) {
    --el-switch-on-color: var(--el-color-primary);
  }
}

.chat-web-search-hint {
  font-size: var(--el-font-size-extra-small);
  color: var(--el-text-color-placeholder);
  margin-left: 4px;
}

// 模型选择器下拉框样式优化
:deep(.chat-model-selector-popper) {
  .chat-model-option {
    padding: 10px 12px;
    transition: all 0.2s;
    
    &:hover {
      background: var(--el-fill-color-light);
    }
    
    &.selected {
      background: var(--el-color-primary-light-9);
      color: var(--el-color-primary);
    }
  }
  
  .chat-model-option-content {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    width: 100%;
  }
  
  .chat-model-option-label {
    font-weight: 500;
    color: var(--el-text-color-primary);
    flex: 1;
    min-width: 0;
  }
  
  .chat-model-option-tag {
    flex-shrink: 0;
    font-size: 11px;
    padding: 2px 6px;
    height: auto;
    line-height: 1.4;
  }
}

.chat-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  
  :deep(.el-button) {
    min-width: 80px;
  }
}

// 动画效果
.slide-left-enter-active,
.slide-left-leave-active {
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.slide-left-enter-from {
  transform: translateX(100%);
}

.slide-left-leave-to {
  transform: translateX(100%);
}

.slide-right-enter-active,
.slide-right-leave-active {
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.slide-right-enter-from {
  transform: translateX(-100%);
}

.slide-right-leave-to {
  transform: translateX(-100%);
}

// 响应式设计
@media (max-width: 768px) {
  .ai-chatbot {
    bottom: 16px;
    right: 16px;
  }
  
  .chat-icon {
    width: 52px;
    height: 52px;
    
    :deep(.el-icon) {
      font-size: 24px;
    }
  }
  
  .chat-panel {
    width: 100vw !important;
    max-width: 100vw;
    right: 0;
    border-left: none;
    border-right: none;
    
    &__resizer {
      display: none; // 小屏幕上隐藏拖动手柄
    }
  }
  
  .chat-message {
    &__content {
      max-width: 85%;
    }
  }
}

// 确保在小屏幕上也能正常显示
@media (max-width: 480px) {
  .chat-header {
    padding: 12px 16px;
    
    &__title {
      font-size: 14px;
    }
  }
  
  .chat-body {
    padding: 16px;
  }
  
  .chat-footer {
    padding: 12px;
  }
  
  .chat-message {
    gap: 8px;
    margin-bottom: 12px;
    
    &__avatar {
      width: 32px;
      height: 32px;
      font-size: 16px;
    }
    
    &__content {
      padding: 10px 14px;
      max-width: 80%;
    }
  }
}
</style>

