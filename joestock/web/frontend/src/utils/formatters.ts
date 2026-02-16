/**
 * 数据格式化工具函数
 * 
 * 提供统一的数字、金额、百分比等格式化方法
 */

/**
 * 格式化金额（自动转换为万/亿单位）
 * 
 * @param amount - 金额数值
 * @param decimals - 小数位数，默认2位
 * @returns 格式化后的金额字符串
 * 
 * @example
 * formatAmount(123456789) // '1.23亿'
 * formatAmount(12345) // '1.23万'
 * formatAmount(123) // '123.00'
 */
export const formatAmount = (amount: number | string | undefined | null, decimals: number = 2): string => {
  if (amount === null || amount === undefined || amount === '') {
    return '-';
  }
  
  const num = typeof amount === 'string' ? parseFloat(amount) : amount;
  
  if (isNaN(num)) {
    return '-';
  }
  
  const absNum = Math.abs(num);
  const sign = num < 0 ? '-' : '';
  
  if (absNum >= 100000000) {
    return `${sign}${(absNum / 100000000).toFixed(decimals)}亿`;
  } else if (absNum >= 10000) {
    return `${sign}${(absNum / 10000).toFixed(decimals)}万`;
  }
  
  return `${sign}${absNum.toFixed(decimals)}`;
};

/**
 * 格式化成交量（自动转换为万/亿单位）
 * 
 * @param volume - 成交量数值
 * @param decimals - 小数位数，默认2位
 * @returns 格式化后的成交量字符串
 * 
 * @example
 * formatVolume(123456789) // '1.23亿'
 * formatVolume(12345) // '1.23万'
 */
export const formatVolume = (volume: number | string | undefined | null, decimals: number = 2): string => {
  return formatAmount(volume, decimals);
};

/**
 * 格式化百分比
 * 
 * @param value - 百分比数值
 * @param decimals - 小数位数，默认2位
 * @param showSign - 是否显示正负号，默认true
 * @returns 格式化后的百分比字符串
 * 
 * @example
 * formatPercent(12.345) // '+12.35%'
 * formatPercent(-5.67) // '-5.67%'
 * formatPercent(0) // '0.00%'
 */
export const formatPercent = (
  value: number | string | undefined | null, 
  decimals: number = 2,
  showSign: boolean = true
): string => {
  if (value === null || value === undefined || value === '') {
    return '-';
  }
  
  const num = typeof value === 'string' ? parseFloat(value) : value;
  
  if (isNaN(num)) {
    return '-';
  }
  
  const formatted = Math.abs(num).toFixed(decimals);
  
  if (showSign && num > 0) {
    return `+${formatted}%`;
  } else if (num < 0) {
    return `-${formatted}%`;
  }
  
  return `${formatted}%`;
};

/**
 * 格式化价格
 * 
 * @param price - 价格数值
 * @param decimals - 小数位数，默认2位
 * @returns 格式化后的价格字符串
 * 
 * @example
 * formatPrice(12.345) // '12.35'
 * formatPrice(100) // '100.00'
 */
export const formatPrice = (price: number | string | undefined | null, decimals: number = 2): string => {
  if (price === null || price === undefined || price === '') {
    return '-';
  }
  
  const num = typeof price === 'string' ? parseFloat(price) : price;
  
  if (isNaN(num)) {
    return '-';
  }
  
  return num.toFixed(decimals);
};

/**
 * 格式化整数（添加千分位分隔符）
 * 
 * @param value - 整数值
 * @returns 格式化后的整数字符串
 * 
 * @example
 * formatNumber(1234567) // '1,234,567'
 */
export const formatNumber = (value: number | string | undefined | null): string => {
  if (value === null || value === undefined || value === '') {
    return '-';
  }
  
  const num = typeof value === 'string' ? parseInt(value, 10) : value;
  
  if (isNaN(num)) {
    return '-';
  }
  
  return num.toLocaleString('zh-CN');
};

/**
 * 格式化日期
 * 
 * @param date - 日期字符串或Date对象
 * @param format - 格式，默认'YYYY-MM-DD'
 * @returns 格式化后的日期字符串
 * 
 * @example
 * formatDate('2024-01-15') // '2024-01-15'
 * formatDate(new Date()) // '2024-01-15'
 */
export const formatDate = (date: string | Date | undefined | null, format: string = 'YYYY-MM-DD'): string => {
  if (!date) {
    return '-';
  }
  
  let dateObj: Date;
  
  if (typeof date === 'string') {
    dateObj = new Date(date);
  } else {
    dateObj = date;
  }
  
  if (isNaN(dateObj.getTime())) {
    return '-';
  }
  
  const year = dateObj.getFullYear();
  const month = String(dateObj.getMonth() + 1).padStart(2, '0');
  const day = String(dateObj.getDate()).padStart(2, '0');
  const hours = String(dateObj.getHours()).padStart(2, '0');
  const minutes = String(dateObj.getMinutes()).padStart(2, '0');
  const seconds = String(dateObj.getSeconds()).padStart(2, '0');
  
  return format
    .replace('YYYY', String(year))
    .replace('MM', month)
    .replace('DD', day)
    .replace('HH', hours)
    .replace('mm', minutes)
    .replace('ss', seconds);
};

/**
 * 格式化时间（仅时间部分）
 * 
 * @param timeStr - 时间字符串
 * @returns 格式化后的时间字符串
 * 
 * @example
 * formatTime('2024-01-15 14:30:00') // '14:30:00'
 */
export const formatTime = (timeStr: string | undefined | null): string => {
  if (!timeStr) {
    return '-';
  }
  
  const parts = timeStr.split(' ');
  if (parts.length > 1) {
    return parts[1];
  }
  
  return timeStr;
};

/**
 * 获取涨跌颜色类名
 * 
 * @param value - 涨跌值
 * @returns 颜色类名
 * 
 * @example
 * getValueColorClass(5.5) // 'positive'
 * getValueColorClass(-3.2) // 'negative'
 * getValueColorClass(0) // ''
 */
export const getValueColorClass = (value: number | string | undefined | null): string => {
  if (value === null || value === undefined || value === '') {
    return '';
  }
  
  const num = typeof value === 'string' ? parseFloat(value) : value;
  
  if (isNaN(num)) {
    return '';
  }
  
  if (num > 0) {
    return 'positive';
  } else if (num < 0) {
    return 'negative';
  }
  
  return '';
};

/**
 * 格式化股票代码（补齐6位）
 * 
 * @param code - 股票代码
 * @returns 格式化后的股票代码
 * 
 * @example
 * formatStockCode('1') // '000001'
 * formatStockCode('600000') // '600000'
 */
export const formatStockCode = (code: string | number | undefined | null): string => {
  if (code === null || code === undefined || code === '') {
    return '-';
  }
  
  const codeStr = String(code);
  return codeStr.padStart(6, '0');
};
