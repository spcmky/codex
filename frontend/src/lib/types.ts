export interface Document {
  id: string;
  name: string;
  page_count: number;
  chunk_count: number;
}

export interface DocumentListResponse {
  items: Document[];
  total: number;
}

export interface Citation {
  index: number;
  document_name: string;
  page_numbers: string;
  text_preview: string;
}

export interface QueryMetadata {
  input_tokens: number;
  output_tokens: number;
  model: string;
  stop_reason: string;
}

export type SSEFrame =
  | { type: "token"; data: string }
  | { type: "sources"; data: Citation[] }
  | { type: "metadata"; data: QueryMetadata }
  | { type: "error"; data: { code: string; message: string } }
  | { type: "warning"; data: string }
  | { type: "done" };

export interface QueryRequest {
  query: string;
  document_ids?: string[];
  top_k?: number;
}

export interface UploadResponse {
  id: string;
  name: string;
  page_count: number;
  chunk_count: number;
}

export interface AppConfig {
  max_file_size_mb: number;
  allowed_mime_types: string[];
  llm_model: string;
  max_tokens: number;
  embedding_model: string;
  chunk_target_tokens: number;
  rate_limit_rpm: number;
  cost_input_rate: number;
  cost_output_rate: number;
}

export interface ApiError {
  detail: {
    code: string;
    message: string;
  };
}
