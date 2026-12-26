/**
 * Types for the personal agent features: memory (#23), My Files (#25),
 * routines (#27) and connected accounts (#26).
 */

export type MemoryCategory = 'preference' | 'about_me' | 'work' | 'other';

export interface MemoryFact {
  id: string;
  short_id: string;
  text: string;
  category: MemoryCategory;
  source: 'user' | 'agent' | 'import';
  conversation_id: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface MemoryMeta {
  enabled: boolean;
  count: number;
  /** null means unlimited. */
  limit: number | null;
}

export interface MemoryList extends MemoryMeta {
  results: MemoryFact[];
}

export interface MemoryExport {
  format: 'montlify-memory';
  version: number;
  exported_at: string;
  facts: { text: string; category: MemoryCategory; created_at?: string }[];
}

export interface MemoryImportResult extends MemoryMeta {
  created: number;
  skipped: number;
  errors: string[];
}

export interface MyFile {
  id: string;
  title: string;
  source_type: 'upload' | 'url' | 'text';
  source_url: string | null;
  filename: string | null;
  mime_type: string;
  size_bytes: number;
  page_count: number | null;
  char_count: number;
  chunk_count: number;
  /** Passages have embeddings, so search also matches meaning. */
  semantic: boolean;
  status: 'ready' | 'failed';
  created_at: string | null;
}

export interface MyFilesUsage {
  documents: number;
  chunks: number;
  max_documents: number | null;
  max_chunks: number | null;
  max_upload_mb: number;
  semantic_search: boolean;
}

export interface MyFilesList {
  usage: MyFilesUsage;
  results: MyFile[];
}

export interface FileSearchHit {
  document_id: string;
  title: string;
  page: number | null;
  cite_as: string;
  source_url: string | null;
  text: string;
  score: number;
}

export type RoutineFrequency = 'daily' | 'weekdays' | 'weekly';

export interface Routine {
  id: string;
  name: string;
  prompt: string;
  agent_id: string | null;
  agent_name: string | null;
  frequency: RoutineFrequency;
  /** 0 = Monday; only for weekly routines. */
  weekday: number | null;
  /** Local time, "HH:MM". */
  time_of_day: string;
  timezone: string;
  delivery: 'email' | 'app';
  enabled: boolean;
  next_run_at: string | null;
  last_run_at: string | null;
  last_status: string | null;
  last_error: string | null;
  last_conversation_id: string | null;
  consecutive_failures: number;
  created_at: string | null;
}

export interface RoutineList {
  count: number;
  limit: number | null;
  results: Routine[];
}

export type RoutineInput = Partial<
  Pick<Routine, 'name' | 'prompt' | 'agent_id' | 'frequency' | 'weekday' | 'time_of_day' | 'timezone' | 'delivery' | 'enabled'>
>;

export interface RoutineRunResult {
  status: string;
  conversation?: string;
  emailed?: boolean;
  reason?: string;
  routine: Routine;
}

export type GoogleService = 'gmail' | 'calendar' | 'drive';

export interface GoogleConnection {
  /** The server has a Google OAuth client set up. */
  configured: boolean;
  connected: boolean;
  email: string | null;
  services: GoogleService[];
  status: 'active' | 'error' | null;
  last_error: string | null;
  connected_at: string | null;
  available_services: { key: GoogleService; label: string }[];
}
