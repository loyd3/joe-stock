import http from '../http';

export const fetchDatabaseInfo = () => http.get('/api/database/info');

export const fetchLatestDates = () => http.get('/api/data/latest');

export const fetchStatistics = (tableName: string) =>
  http.get('/api/data/statistics', {
    params: { table_name: tableName }
  });

export const exportTableData = (tableName: string) =>
  http.get('/api/data/export', {
    params: { table_name: tableName }
  });

export interface ExecuteTaskPayload {
  task_type: string;
  /** 单日，与 date_start/date_end 二选一 */
  date?: string;
  date_start?: string;
  date_end?: string;
}

export const executeTask = (payload: ExecuteTaskPayload) =>
  http.post('/api/task/execute', payload);

export const fetchTaskStatus = (taskId: string) =>
  http.get('/api/task/status', {
    params: { task_id: taskId }
  });

