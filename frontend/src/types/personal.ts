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
