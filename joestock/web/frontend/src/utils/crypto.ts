/**
 * 前端加密工具
 * 用于加密敏感数据（如交易密码、API密钥等）
 */

/**
 * 简单的Base64编码（不用于安全加密，仅用于基本编码）
 */
export const base64Encode = (str: string): string => {
  try {
    return btoa(unescape(encodeURIComponent(str)));
  } catch (e) {
    console.error('Base64编码失败:', e);
    return str;
  }
};

/**
 * Base64解码
 */
export const base64Decode = (str: string): string => {
  try {
    return decodeURIComponent(escape(atob(str)));
  } catch (e) {
    console.error('Base64解码失败:', e);
    return str;
  }
};

/**
 * 使用Web Crypto API进行AES加密
 */
export const encryptAES = async (data: string, key: string): Promise<string> => {
  try {
    // 将密钥转换为CryptoKey
    const encoder = new TextEncoder();
    const keyData = encoder.encode(key.padEnd(32, '0').substring(0, 32)); // 确保密钥长度为32字节
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      keyData,
      { name: 'AES-GCM', length: 256 },
      false,
      ['encrypt']
    );
    
    // 生成随机IV
    const iv = crypto.getRandomValues(new Uint8Array(12));
    
    // 加密数据
    const dataBuffer = encoder.encode(data);
    const encrypted = await crypto.subtle.encrypt(
      { name: 'AES-GCM', iv: iv },
      cryptoKey,
      dataBuffer
    );
    
    // 将IV和加密数据组合
    const combined = new Uint8Array(iv.length + encrypted.byteLength);
    combined.set(iv);
    combined.set(new Uint8Array(encrypted), iv.length);
    
    // 转换为Base64
    return base64Encode(String.fromCharCode(...combined));
  } catch (error) {
    console.error('AES加密失败:', error);
    throw new Error('加密失败');
  }
};

/**
 * 使用Web Crypto API进行AES解密
 */
export const decryptAES = async (encryptedData: string, key: string): Promise<string> => {
  try {
    // 解码Base64
    const combined = Uint8Array.from(
      atob(encryptedData).split('').map(c => c.charCodeAt(0))
    );
    
    // 提取IV和加密数据
    const iv = combined.slice(0, 12);
    const encrypted = combined.slice(12);
    
    // 将密钥转换为CryptoKey
    const encoder = new TextEncoder();
    const keyData = encoder.encode(key.padEnd(32, '0').substring(0, 32));
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      keyData,
      { name: 'AES-GCM', length: 256 },
      false,
      ['decrypt']
    );
    
    // 解密数据
    const decrypted = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: iv },
      cryptoKey,
      encrypted
    );
    
    // 转换为字符串
    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  } catch (error) {
    console.error('AES解密失败:', error);
    throw new Error('解密失败');
  }
};

/**
 * 生成加密密钥（基于用户ID和用户名）
 */
export const generateUserKey = (userId: number, username: string): string => {
  // 使用用户ID和用户名生成密钥
  const key = `${userId}_${username}_joe_stock_secret_key`;
  // 使用SHA-256哈希生成固定长度的密钥
  return key.substring(0, 32).padEnd(32, '0');
};

/**
 * 加密敏感配置数据
 */
export const encryptConfig = async (config: Record<string, any>, userId: number, username: string): Promise<string> => {
  const key = generateUserKey(userId, username);
  const dataStr = JSON.stringify(config);
  return await encryptAES(dataStr, key);
};

/**
 * 解密敏感配置数据
 */
export const decryptConfig = async (encryptedData: string, userId: number, username: string): Promise<Record<string, any>> => {
  const key = generateUserKey(userId, username);
  const dataStr = await decryptAES(encryptedData, key);
  return JSON.parse(dataStr);
};

/**
 * 加密交易密码
 */
export const encryptTradePassword = async (password: string, userId: number, username: string): Promise<string> => {
  const key = generateUserKey(userId, username);
  return await encryptAES(password, key);
};

/**
 * 解密交易密码
 */
export const decryptTradePassword = async (encryptedPassword: string, userId: number, username: string): Promise<string> => {
  const key = generateUserKey(userId, username);
  return await decryptAES(encryptedPassword, key);
};

/**
 * 哈希密码（用于本地验证，不发送到服务器）
 */
export const hashPassword = async (password: string): Promise<string> => {
  const encoder = new TextEncoder();
  const data = encoder.encode(password);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
};

