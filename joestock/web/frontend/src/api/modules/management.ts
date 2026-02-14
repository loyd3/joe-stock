import http from '../http';

/**
 * 系统管理模块 API
 *
 * 本模块提供系统管理和数据管理相关的API接口，包括：
 * - 数据库信息查询
 * - 数据统计
 * - 数据导出
 * - 任务执行和状态监控
 *
 * 使用示例：
 * ```typescript
 * import { fetchDatabaseInfo, fetchStatistics, executeTask } from '@/api/modules/management';
 *
 * // 获取数据库信息
 * const dbInfo = await fetchDatabaseInfo();
 *
 * // 获取表统计
 * const stats = await fetchStatistics('cn_stock_spot');
 *
 * // 执行任务
 * const task = await executeTask({ task_type: 'daily_update', date: '2024-01-15' });
 * ```
 */

/**
 * 执行任务请求参数接口
 *
 * @interface ExecuteTaskPayload
 *
 * @property {string} task_type - 任务类型，如'daily_update'、'data_sync'
 * @property {string} [date] - 执行日期，与date_start/date_end二选一
 * @property {string} [date_start] - 日期范围开始
 * @property {string} [date_end] - 日期范围结束
 *
 * @example
 * ```typescript
 * const payload: ExecuteTaskPayload = {
 *   task_type: 'daily_update',
 *   date: '2024-01-15'
 * };
 *
 * // 或日期范围
 * const payload: ExecuteTaskPayload = {
 *   task_type: 'history_sync',
 *   date_start: '2024-01-01',
 *   date_end: '2024-01-31'
 * };
 * ```
 */
export interface ExecuteTaskPayload {
  task_type: string;
  /** 单日，与 date_start/date_end 二选一 */
  date?: string;
  date_start?: string;
  date_end?: string;
}

/**
 * 获取数据库信息
 *
 * 获取数据库的基本信息，包括版本、连接状态、表数量等。
 *
 * @function fetchDatabaseInfo
 * @returns {Promise<any>} 返回数据库信息
 *
 * @example
 * ```typescript
 * const DatabaseInfoCard = () => {
 *   const [info, setInfo] = useState<any>(null);
 *
 *   useEffect(() => {
 *     fetchDatabaseInfo().then(setInfo);
 *   }, []);
 *
 *   return (
 *     <Card>
 *       <p>数据库版本: {info?.version}</p>
 *       <p>表数量: {info?.table_count}</p>
 *       <p>连接状态: {info?.connected ? '正常' : '异常'}</p>
 *     </Card>
 *   );
 * };
 * ```
 */
export const fetchDatabaseInfo = () => http.get('/api/database/info');

/**
 * 获取最新数据日期
 *
 * 获取各数据表的最新数据日期。
 *
 * @function fetchLatestDates
 * @returns {Promise<any>} 返回各表最新日期
 *
 * @example
 * ```typescript
 * const LatestDatesComponent = () => {
 *   const [dates, setDates] = useState<Record<string, string>>({});
 *
 *   useEffect(() => {
 *     fetchLatestDates().then(result => {
 *       setDates(result.data);
 *     });
 *   }, []);
 *
 *   return (
 *     <List
 *       dataSource={Object.entries(dates)}
 *       renderItem={([table, date]) => (
 *         <List.Item>
 *           <span>{table}</span>
 *           <span>{date}</span>
 *         </List.Item>
 *       )}
 *     />
 *   );
 * };
 * ```
 */
export const fetchLatestDates = () => http.get('/api/data/latest');

/**
 * 获取表统计信息
 *
 * 获取指定数据表的统计信息，包括记录数、字段信息、数据分布等。
 *
 * @function fetchStatistics
 * @param {string} tableName - 表名
 * @returns {Promise<any>} 返回统计信息
 *
 * @example
 * ```typescript
 * const TableStatsComponent = ({ tableName }: { tableName: string }) => {
 *   const [stats, setStats] = useState<any>(null);
 *
 *   useEffect(() => {
 *     fetchStatistics(tableName).then(setStats);
 *   }, [tableName]);
 *
 *   return (
 *     <div>
 *       <p>记录数: {stats?.row_count}</p>
 *       <p>字段数: {stats?.column_count}</p>
 *       <p>数据大小: {stats?.data_size}</p>
 *     </div>
 *   );
 * };
 * ```
 */
export const fetchStatistics = (tableName: string) =>
  http.get('/api/data/statistics', {
    params: { table_name: tableName }
  });

/**
 * 导出表数据
 *
 * 导出指定表的数据为文件下载。
 *
 * @function exportTableData
 * @param {string} tableName - 表名
 * @returns {Promise<any>} 返回导出结果
 *
 * @example
 * ```typescript
 * const handleExport = async (tableName: string) => {
 *   try {
 *     const result = await exportTableData(tableName);
 *     message.success('导出成功');
 *     // 下载文件
 *     const blob = new Blob([result.data]);
 *     const url = window.URL.createObjectURL(blob);
 *     const link = document.createElement('a');
 *     link.href = url;
 *     link.download = `${tableName}.csv`;
 *     link.click();
 *   } catch (error) {
 *     message.error('导出失败');
 *   }
 * };
 * ```
 */
export const exportTableData = (tableName: string) =>
  http.get('/api/data/export', {
    params: { table_name: tableName }
  });

/**
 * 执行任务
 *
 * 执行指定的后台任务，如数据更新、同步等。
 *
 * @function executeTask
 * @param {ExecuteTaskPayload} payload - 任务参数
 * @returns {Promise<any>} 返回任务信息
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const TaskExecutor = () => {
 *   const [taskId, setTaskId] = useState<string | null>(null);
 *
 *   const handleExecute = async () => {
 *     const result = await executeTask({
 *       task_type: 'daily_update',
 *       date: '2024-01-15'
 *     });
 *     setTaskId(result.task_id);
 *     message.success('任务已启动');
 *   };
 *
 *   return (
 *     <Button onClick={handleExecute}>
 *       执行每日更新
 *     </Button>
 *   );
 * };
 * ```
 */
export const executeTask = (payload: ExecuteTaskPayload) =>
  http.post('/api/task/execute', payload);

/**
 * 获取任务状态
 *
 * 获取指定任务的执行状态和进度。
 *
 * @function fetchTaskStatus
 * @param {string} taskId - 任务ID
 * @returns {Promise<any>} 返回任务状态
 *
 * @example
 * ```typescript
 * const TaskStatusComponent = ({ taskId }: { taskId: string }) => {
 *   const [status, setStatus] = useState<any>(null);
 *
 *   useEffect(() => {
 *     const interval = setInterval(async () => {
 *       const result = await fetchTaskStatus(taskId);
 *       setStatus(result);
 *       if (result.status === 'completed' || result.status === 'failed') {
 *         clearInterval(interval);
 *       }
 *     }, 2000);
 *
 *     return () => clearInterval(interval);
 *   }, [taskId]);
 *
 *   return (
 *     <Progress
 *       percent={status?.progress}
 *       status={status?.status === 'failed' ? 'exception' : 'active'}
 *     />
 *   );
 * };
 * ```
 */
export const fetchTaskStatus = (taskId: string) =>
  http.get('/api/task/status', {
    params: { task_id: taskId }
  });
