import http from '../http';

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
}

export interface SendChatMessageResponse {
  status: string;
  content: string;
  message?: string;
}

/**
 * 发送聊天消息
 */
export const sendChatMessage = async (
  params: SendChatMessageParams
): Promise<SendChatMessageResponse> => {
  const response = await http.post('/api/chatbot/message', params);
  return response;
};

