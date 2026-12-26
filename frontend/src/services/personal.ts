/**
 * API client for the personal agent features (memory, My Files, routines,
 * connected accounts). Types live in `types/personal.ts`.
 */

import { apiClient } from './api';
import {
  FileSearchHit,
  GoogleConnection,
  GoogleService,
  MemoryCategory,
  MemoryExport,
  MemoryFact,
  MemoryImportResult,
  MemoryList,
  MemoryMeta,
  MyFile,
  MyFilesList,
  Routine,
  RoutineInput,
  RoutineList,
  RoutineRunResult,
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

export const filesService = {
  list: () => apiClient.get<MyFilesList>(`${BASE}/files/`),
  upload: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiClient.postFormData<MyFile>(`${BASE}/files/`, form);
  },
  addUrl: (url: string) => apiClient.post<MyFile>(`${BASE}/files/`, { url }),
  addText: (title: string, text: string) => apiClient.post<MyFile>(`${BASE}/files/`, { title, text }),
  rename: (id: string, title: string) => apiClient.patch<MyFile>(`${BASE}/files/${id}/`, { title }),
  remove: (id: string) => apiClient.delete<void>(`${BASE}/files/${id}/`),
  search: (query: string) =>
    apiClient.post<{ query: string; results: FileSearchHit[] }>(`${BASE}/files/search/`, { query }),
};

export const routinesService = {
  list: () => apiClient.get<RoutineList>(`${BASE}/routines/`),
  create: (input: RoutineInput) => apiClient.post<Routine>(`${BASE}/routines/`, input),
  update: (id: string, input: RoutineInput) => apiClient.patch<Routine>(`${BASE}/routines/${id}/`, input),
  remove: (id: string) => apiClient.delete<void>(`${BASE}/routines/${id}/`),
  runNow: (id: string) => apiClient.post<RoutineRunResult>(`${BASE}/routines/${id}/run/`),
};

export const connectionsService = {
  list: () => apiClient.get<{ google: GoogleConnection }>(`${BASE}/connections/`),
  startGoogle: (services: GoogleService[]) =>
    apiClient.post<{ authorize_url: string }>(`${BASE}/connections/google/start/`, { services }),
  disconnectGoogle: () => apiClient.delete<void>(`${BASE}/connections/google/`),
};
