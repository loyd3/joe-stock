import { chatbotHttp } from '../http';

/**
 * AI Chatbot API
 */

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface SendChatMessageParams {
  message: string;
  history?: ChatMessage[];
  conversation_id?: string;
  enable_web_search?: boolean;
  model?: string;
  provider?: string;
}

export interface SendChatMessageResponse {
  status: string;
  content: string;
  message?: string;
  conversation_id?: string;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
}

export interface ConversationMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: number;
}

export interface GetConversationsResponse {
  status: string;
  data: {
    conversations: Conversation[];
  };
  message?: string;
}

export interface GetConversationMessagesResponse {
  status: string;
  data: {
    conversation_id: string;
    messages: ConversationMessage[];
  };
  message?: string;
}

/**
 * 发送聊天消息（流式传输）
 */
export const sendChatMessage = async (
  params: SendChatMessageParams,
  onChunk?: (chunk: string) => void,
  onComplete?: (fullContent: string, conversationId?: string) => void,
  onError?: (error: string) => void
): Promise<SendChatMessageResponse> => {
  // 如果提供了回调函数，使用流式传输
  if (onChunk || onComplete) {
    try {
      const response = await fetch('/joestock/api/chatbot/message', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...params,
          stream: true
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let fullContent = '';
      let conversationId: string | undefined;
      let buffer = ''; // 用于缓冲不完整的数据行

      if (!reader) {
        throw new Error('无法读取响应流');
      }

      while (true) {
        const { done, value } = await reader.read();
        if (done) {
          // 处理剩余的缓冲区数据
          if (buffer.trim()) {
            const lines = buffer.split('\n');
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                try {
                  const data = JSON.parse(line.slice(6));
                  if (data.type === 'end') {
                    conversationId = data.conversation_id || conversationId;
                  }
                } catch (e) {
                  // 忽略解析错误
                }
              }
            }
          }
          break;
        }

        // 解码数据并添加到缓冲区
        buffer += decoder.decode(value, { stream: true });
        
        // 处理完整的行（以 \n 结尾）
        const lines = buffer.split('\n');
        // 保留最后一行（可能不完整）在缓冲区
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.trim() && line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              if (data.type === 'start') {
                conversationId = data.conversation_id;
              } else if (data.type === 'chunk' && data.content) {
                fullContent += data.content;
                onChunk?.(data.content);
              } else if (data.type === 'end') {
                conversationId = data.conversation_id || conversationId;
                onComplete?.(fullContent, conversationId);
                return {
                  status: 'success',
                  content: fullContent,
                  conversation_id: conversationId
                };
              } else if (data.type === 'error') {
                const errorMsg = data.message || '未知错误';
                onError?.(errorMsg);
                throw new Error(errorMsg);
              }
            } catch (e) {
              // 忽略 JSON 解析错误（可能是部分数据）
              console.debug('解析 SSE 数据失败:', e, line);
            }
          }
        }
      }

      onComplete?.(fullContent, conversationId);
      return {
        status: 'success',
        content: fullContent,
        conversation_id: conversationId
      };
    } catch (error: any) {
      const errorMsg = error?.message || '网络错误';
      onError?.(errorMsg);
      throw error;
    }
  } else {
    // 非流式传输（兼容旧版本）
    const response = await chatbotHttp.post('/api/chatbot/message', {
      ...params,
      stream: false
    });
    return response;
  }
};

/**
 * 获取对话列表
 */
export const getConversations = async (): Promise<GetConversationsResponse> => {
  const response = await chatbotHttp.get('/api/chatbot/message');
  return response;
};

/**
 * 获取指定对话的消息历史
 */
export const getConversationMessages = async (
  conversationId: string
): Promise<GetConversationMessagesResponse> => {
  const response = await chatbotHttp.get(`/api/chatbot/message?conversation_id=${conversationId}`);
  return response;
};

/**
 * 清除指定对话的消息
 */
export const clearConversationMessages = async (
  conversationId: string
): Promise<{ status: string; message: string; deleted_count?: number }> => {
  const response = await chatbotHttp.delete(`/api/chatbot/message?conversation_id=${conversationId}&action=clear_messages`);
  return response;
};

/**
 * 删除整个对话（包括消息）
 */
export const deleteConversation = async (
  conversationId: string
): Promise<{ status: string; message: string; deleted_count?: number }> => {
  const response = await chatbotHttp.delete(`/api/chatbot/message?conversation_id=${conversationId}&action=delete_conversation`);
  return response;
};

