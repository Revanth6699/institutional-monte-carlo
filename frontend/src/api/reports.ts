import { api } from './client';

export const generateResearchReport = (payload: unknown, format: 'pdf' | 'csv' | 'json') =>
  api.post('/reports/research', { ...(payload as Record<string, unknown>), format }, { responseType: 'blob' });
