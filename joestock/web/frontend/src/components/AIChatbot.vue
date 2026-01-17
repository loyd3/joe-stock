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
      <div v-if="isOpen" class="chat-panel">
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
              text 
              class="chat-header__new"
              @click="createNewConversation"
            >
              <el-icon :size="18"><Plus /></el-icon>
            </el-button>
            <el-button 
              text 
              class="chat-header__close"
              @click="toggleChat"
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
                    {{ conversation.title }}
                    <el-button 
                      text 
                      size="small"
                      class="conversation-item__edit"
                      @click.stop="startEditTitle(conversation.id)"
                    >
                      <el-icon :size="14"><Edit /></el-icon>
                    </el-button>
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
              <!-- eslint-disable-next-line vue/no-v-html -->
              <div class="chat-message__text" v-html="formatMessage(message.content)"></div>
              <div class="chat-message__time">{{ formatTime(message.timestamp) }}</div>
            </div>
          </div>
          
          <!-- 加载中提示 -->
          <div v-if="isLoading" class="chat-message chat-message--assistant">
            <div class="chat-message__avatar">
              <el-icon :size="20"><Service /></el-icon>
            </div>
            <div class="chat-message__content">
              <div class="chat-message__text">
                <el-icon class="is-loading" :size="16"><Loading /></el-icon>
                <span style="margin-left: 8px;">AI 正在思考中...</span>
              </div>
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
              placeholder="输入您的问题..."
              @keydown.ctrl.enter="sendMessage"
              @keydown.meta.enter="sendMessage"
            />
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
            <el-button 
              :disabled="isLoading || currentMessages.length === 0"
              @click="createNewConversation"
            >
              新对话
            </el-button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, watch, computed } from 'vue';
import { ChatDotRound, Close, User, Service, Loading, Plus, Document, Delete, Edit } from '@element-plus/icons-vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { sendChatMessage } from '@/api/modules/chatbot';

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
const switchConversation = (conversationId: string) => {
  currentConversationId.value = conversationId;
  showConversationList.value = false;
  nextTick(() => {
    scrollToBottom();
  });
};

// 删除对话
const deleteConversation = async (conversationId: string) => {
  try {
    await ElMessageBox.confirm('确定要删除这个对话吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    const index = conversations.value.findIndex(c => c.id === conversationId);
    if (index > -1) {
      conversations.value.splice(index, 1);
      
      // 如果删除的是当前对话，切换到其他对话或创建新对话
      if (currentConversationId.value === conversationId) {
        if (conversations.value.length > 0) {
          currentConversationId.value = conversations.value[0].id;
        } else {
          createNewConversation();
        }
      }
    }
  } catch {
    // 用户取消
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

// 切换聊天框显示/隐藏
const toggleChat = () => {
  isOpen.value = !isOpen.value;
  if (isOpen.value) {
    // 如果没有对话，创建新对话
    if (conversations.value.length === 0) {
      createNewConversation();
    } else if (!currentConversationId.value) {
      currentConversationId.value = conversations.value[0].id;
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

// 更新主内容区域的类名
const updateMainContentClass = () => {
  nextTick(() => {
    const contentEl = document.querySelector('.app-shell__content');
    if (contentEl) {
      if (isOpen.value) {
        contentEl.classList.add('chatbot-open');
      } else {
        contentEl.classList.remove('chatbot-open');
      }
    }
  });
};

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

  // 发送到后端
  isLoading.value = true;
  try {
    const history = conversation.messages.slice(0, -1).map(msg => ({
      role: msg.role,
      content: msg.content
    }));
    
    const response = await sendChatMessage({
      message,
      history
    });

    const assistantMessage: ChatMessage = {
      role: 'assistant',
      content: response.content || '抱歉，我无法回答这个问题。',
      timestamp: Date.now()
    };
    conversation.messages.push(assistantMessage);
    conversation.updatedAt = Date.now();
  } catch (error: unknown) {
    console.error('发送消息失败:', error);
    const errorMessage = error as { message?: string };
    const errorContent = errorMessage?.message || '网络错误，请稍后重试';
    const assistantMessage: ChatMessage = {
      role: 'assistant',
      content: `抱歉，发生了错误：${errorContent}`,
      timestamp: Date.now()
    };
    conversation.messages.push(assistantMessage);
    ElMessage.error('发送消息失败，请稍后重试');
  } finally {
    isLoading.value = false;
    await nextTick();
    scrollToBottom();
  }
};

// 滚动到底部
const scrollToBottom = () => {
  if (chatBodyRef.value) {
    chatBodyRef.value.scrollTop = chatBodyRef.value.scrollHeight;
  }
};

// 格式化消息内容（支持 Markdown 和换行）
const formatMessage = (content: string) => {
  if (!content) return '';
  // 转义 HTML
  let formatted = content
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
  // 转换换行
  formatted = formatted.replace(/\n/g, '<br>');
  // 简单的代码块处理
  formatted = formatted.replace(/`([^`]+)`/g, '<code>$1</code>');
  return formatted;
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
    right: 444px; // 当聊天面板打开时，向右移动 420px（面板宽度）+ 24px（原始边距）
    
    @media (max-width: 768px) {
      right: 24px; // 小屏幕上保持在右侧
    }
  }
}

// 全局样式：当chatbot打开时，主内容区域向左移动
:global(.app-shell__content) {
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

:global(.app-shell__content.chatbot-open) {
  transform: translateX(-420px);
  
  @media (max-width: 768px) {
    transform: translateX(-100vw);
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
}

.chat-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--el-color-primary);
  color: white;
  flex-shrink: 0;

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
  &__close {
    color: white;
    border: none;
    
    &:hover {
      background: rgba(255, 255, 255, 0.1);
      color: white;
    }
  }

  &__title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 600;
    font-size: 16px;
    flex: 1;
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
    color: var(--el-color-primary);
    font-size: 12px;
    padding: 2px 4px;
    margin-left: auto;
    
    &:hover {
      color: var(--el-color-primary-light-3);
      background: rgba(96, 125, 139, 0.1);
    }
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
    line-height: 1.6;
    font-size: var(--el-font-size-base);
    white-space: pre-wrap; // 保留换行和空格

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
  margin-bottom: 12px;
  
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
    width: 100vw;
    max-width: 100vw;
    right: 0;
    border-left: none;
    border-right: none;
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

