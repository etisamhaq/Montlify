/**
 * API client for the personal agent features (memory, My Files, routines,
 * connected accounts). Types live in `types/personal.ts`.
 */

import { apiClient } from './api';
import {
  MemoryCategory,
  MemoryExport,
  MemoryFact,
  MemoryImportResult,
  MemoryList,
  MemoryMeta,
} from '../types/personal';

const BASE = '/agents/chat';

export const memoryService = {
  list: () => apiClient.get<MemoryList>(`${BASE}/memory/`),
  add: (text: string, category: MemoryCategory = 'other') =>
    apiClient.post<MemoryFact & { action: string }>(`${BASE}/memory/`, { text, category }),
  update: (id: string, changes: { text?: string; category?: MemoryCategory }) =>
    apiClient.patch<MemoryFact>(`${BASE}/memory/${id}/`, changes),
  remove: (id: string) => apiClient.delete<void>(`${BASE}/memory/${id}/`),
  setEnabled: (enabled: boolean) =>
    apiClient.patch<MemoryMeta>(`${BASE}/memory/settings/`, { enabled }),
  clear: () => apiClient.post<{ deleted: number }>(`${BASE}/memory/clear/`, { confirm: true }),
  exportAll: () => apiClient.get<MemoryExport>(`${BASE}/memory/export/`),
  importFacts: (payload: MemoryExport | string[]) =>
    apiClient.post<MemoryImportResult>(`${BASE}/memory/import/`, payload),
};
