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
