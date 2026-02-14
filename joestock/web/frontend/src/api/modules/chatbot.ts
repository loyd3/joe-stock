import { chatbotHttp } from '../http';

/**
 * AI Chatbot API 模块
 *
 * 本模块提供AI聊天机器人相关的所有API接口，包括：
 * - 发送聊天消息（支持流式传输）
 * - 对话历史管理
 * - 对话列表管理
 *
 * 使用示例：
 * ```typescript
 * import { sendChatMessage, getConversations, deleteConversation } from '@/api/modules/chatbot';
 *
 * // 发送消息（流式）
 * await sendChatMessage(
 *   { message: '你好', enable_web_search: true },
 *   (chunk) => console.log('收到:', chunk),
 *   (full) => console.log('完整回复:', full)
 * );
 *
 * // 获取对话列表
 * const conversations = await getConversations();
 * ```
 */

/**
 * 聊天消息接口
 *
 * @interface ChatMessage
 *
 * @property {'user' | 'assistant'} role - 消息角色
 * @property {string} content - 消息内容
 *
 * @example
 * ```typescript
 * const message: ChatMessage = {
 *   role: 'user',
 *   content: '分析一下贵州茅台'
 * };
 * ```
 */
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

/**
 * 发送聊天消息请求参数接口
 *
 * @interface SendChatMessageParams
 *
 * @property {string} message - 用户消息内容
 * @property {ChatMessage[]} [history] - 历史消息上下文
 * @property {string} [conversation_id] - 对话ID，继续已有对话时使用
 * @property {boolean} [enable_web_search] - 是否启用网络搜索
 * @property {string} [model] - 指定使用的模型
 * @property {string} [provider] - 指定LLM提供商
 *
 * @example
 * ```typescript
 * const params: SendChatMessageParams = {
 *   message: '今天大盘怎么样？',
 *   history: [
 *     { role: 'user', content: '你好' },
 *     { role: 'assistant', content: '您好！有什么可以帮助您的？' }
 *   ],
 *   enable_web_search: true,
 *   model: 'deepseek-chat'
 * };
 * ```
 */
export interface SendChatMessageParams {
  message: string;
  history?: ChatMessage[];
  conversation_id?: string;
  enable_web_search?: boolean;
  model?: string;
  provider?: string;
}

/**
 * 发送聊天消息响应接口
 *
 * @interface SendChatMessageResponse
 *
 * @property {string} status - 响应状态
 * @property {string} content - AI回复内容
 * @property {string} [message] - 错误信息
 * @property {string} [conversation_id] - 对话ID
 */
export interface SendChatMessageResponse {
  status: string;
  content: string;
  message?: string;
  conversation_id?: string;
}

/**
 * 对话信息接口
 *
 * @interface Conversation
 *
 * @property {string} id - 对话唯一标识
 * @property {string} title - 对话标题
 * @property {number} createdAt - 创建时间戳
 * @property {number} updatedAt - 最后更新时间戳
 */
export interface Conversation {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
}

/**
 * 对话消息接口
 *
 * @interface ConversationMessage
 *
 * @property {'user' | 'assistant'} role - 消息角色
 * @property {string} content - 消息内容
 * @property {number} timestamp - 消息时间戳
 */
export interface ConversationMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: number;
}

/**
 * 获取对话列表响应接口
 *
 * @interface GetConversationsResponse
 *
 * @property {string} status - 响应状态
 * @property {Object} data - 响应数据
 * @property {Conversation[]} data.conversations - 对话列表
 * @property {string} [message] - 错误信息
 */
export interface GetConversationsResponse {
  status: string;
  data: {
    conversations: Conversation[];
  };
  message?: string;
}

/**
 * 获取对话消息响应接口
 *
 * @interface GetConversationMessagesResponse
 *
 * @property {string} status - 响应状态
 * @property {Object} data - 响应数据
 * @property {string} data.conversation_id - 对话ID
 * @property {ConversationMessage[]} data.messages - 消息列表
 * @property {string} [message] - 错误信息
 */
export interface GetConversationMessagesResponse {
  status: string;
  data: {
    conversation_id: string;
    messages: ConversationMessage[];
  };
  message?: string;
}

/**
 * 发送聊天消息（支持流式传输）
 *
 * 向AI聊天机器人发送消息，支持流式传输实时获取回复。如果提供了回调函数，
 * 将使用SSE流式传输；否则使用普通HTTP请求。
 *
 * @async
 * @function sendChatMessage
 * @param {SendChatMessageParams} params - 消息参数
 * @param {(chunk: string) => void} [onChunk] - 接收到内容片段时的回调
 * @param {(fullContent: string, conversationId?: string) => void} [onComplete] - 接收完成时的回调
 * @param {(error: string) => void} [onError] - 发生错误时的回调
 * @returns {Promise<SendChatMessageResponse>} 返回AI回复
 *
 * @throws {Error} 网络错误或服务器错误
 *
 * @example
 * ```typescript
 * // 流式传输
 * await sendChatMessage(
 *   { message: '分析一下茅台股票', enable_web_search: true },
 *   (chunk) => {
 *     // 实时显示内容
 *     setStreamingText(prev => prev + chunk);
 *   },
 *   (full, conversationId) => {
 *     // 完成处理
 *     setReply(full);
 *     setConversationId(conversationId);
 *   },
 *   (error) => {
 *     message.error(error);
 *   }
 * );
 *
 * // 非流式传输
 * const response = await sendChatMessage({
 *   message: '你好',
 *   stream: false
 * });
 * console.log(response.content);
 * ```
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
 *
 * 获取当前用户的所有对话列表，按更新时间倒序排列。
 *
 * @async
 * @function getConversations
 * @returns {Promise<GetConversationsResponse>} 返回对话列表
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const ConversationList = () => {
 *   const [conversations, setConversations] = useState<Conversation[]>([]);
 *
 *   useEffect(() => {
 *     getConversations().then(result => {
 *       setConversations(result.data.conversations);
 *     });
 *   }, []);
 *
 *   return (
 *     <List
 *       dataSource={conversations}
 *       renderItem={item => (
 *         <List.Item>
 *           <Link to={`/chat/${item.id}`}>{item.title}</Link>
 *         </List.Item>
 *       )}
 *     />
 *   );
 * };
 * ```
 */
export const getConversations = async (): Promise<GetConversationsResponse> => {
  const response = await chatbotHttp.get('/api/chatbot/message');
  return response;
};

/**
 * 获取指定对话的消息历史
 *
 * 获取特定对话的所有历史消息。
 *
 * @async
 * @function getConversationMessages
 * @param {string} conversationId - 对话ID
 * @returns {Promise<GetConversationMessagesResponse>} 返回消息历史
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 404 - 对话不存在
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const ChatHistory = ({ conversationId }: { conversationId: string }) => {
 *   const [messages, setMessages] = useState<ConversationMessage[]>([]);
 *
 *   useEffect(() => {
 *     getConversationMessages(conversationId).then(result => {
 *       setMessages(result.data.messages);
 *     });
 *   }, [conversationId]);
 *
 *   return <MessageList messages={messages} />;
 * };
 * ```
 */
export const getConversationMessages = async (
  conversationId: string
): Promise<GetConversationMessagesResponse> => {
  const response = await chatbotHttp.get(`/api/chatbot/message?conversation_id=${conversationId}`);
  return response;
};

/**
 * 清除指定对话的消息
 *
 * 清空特定对话中的所有消息，但保留对话本身。
 *
 * @async
 * @function clearConversationMessages
 * @param {string} conversationId - 对话ID
 * @returns {Promise<{ status: string; message: string; deleted_count?: number }>} 返回清除结果
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 404 - 对话不存在
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const handleClearMessages = async (conversationId: string) => {
 *   const result = await clearConversationMessages(conversationId);
 *   message.success(`已清除 ${result.deleted_count} 条消息`);
 * };
 * ```
 */
export const clearConversationMessages = async (
  conversationId: string
): Promise<{ status: string; message: string; deleted_count?: number }> => {
  const response = await chatbotHttp.delete(`/api/chatbot/message?conversation_id=${conversationId}&action=clear_messages`);
  return response;
};

/**
 * 删除整个对话（包括消息）
 *
 * 完全删除指定的对话及其所有消息。
 *
 * @async
 * @function deleteConversation
 * @param {string} conversationId - 对话ID
 * @returns {Promise<{ status: string; message: string; deleted_count?: number }>} 返回删除结果
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 404 - 对话不存在
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const handleDeleteConversation = async (conversationId: string) => {
 *   await deleteConversation(conversationId);
 *   message.success('对话已删除');
 *   // 刷新对话列表
 *   const result = await getConversations();
 *   setConversations(result.data.conversations);
 * };
 * ```
 */
export const deleteConversation = async (
  conversationId: string
): Promise<{ status: string; message: string; deleted_count?: number }> => {
  const response = await chatbotHttp.delete(`/api/chatbot/message?conversation_id=${conversationId}&action=delete_conversation`);
  return response;
};
