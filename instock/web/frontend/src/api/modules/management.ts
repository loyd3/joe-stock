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

export const executeTask = (payload: { task_type: string; date?: string }) =>
  http.post('/api/task/execute', payload);

export const fetchTaskStatus = (taskId: string) =>
  http.get('/api/task/status', {
    params: { task_id: taskId }
  });

