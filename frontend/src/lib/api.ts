import { DocumentListResponse, UploadResponse } from "./types";

const BASE_URL = "/api/v1";

class ApiClientError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let code = "UNKNOWN_ERROR";
    let message = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (body.detail) {
        code = body.detail.code || code;
        message = body.detail.message || message;
      }
    } catch {
      // body was not JSON
    }
    throw new ApiClientError(response.status, code, message);
  }
  return response.json();
}

export async function fetchDocuments(): Promise<DocumentListResponse> {
  const res = await fetch(`${BASE_URL}/documents`);
  return handleResponse<DocumentListResponse>(res);
}

export async function uploadDocument(
  file: File,
  onProgress?: (pct: number) => void,
): Promise<UploadResponse> {
  return new Promise<UploadResponse>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${BASE_URL}/documents`);

    xhr.upload.addEventListener("progress", (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    });

    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        let code = "UPLOAD_ERROR";
        let message = `Upload failed with status ${xhr.status}`;
        try {
          const body = JSON.parse(xhr.responseText);
          if (body.detail) {
            code = body.detail.code || code;
            message = body.detail.message || message;
          }
        } catch {
          // not JSON
        }
        reject(new ApiClientError(xhr.status, code, message));
      }
    });

    xhr.addEventListener("error", () => {
      reject(new ApiClientError(0, "NETWORK_ERROR", "Network error during upload"));
    });

    const formData = new FormData();
    formData.append("file", file);
    xhr.send(formData);
  });
}

export async function deleteDocument(documentId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/documents/${documentId}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    throw new ApiClientError(res.status, "DELETE_ERROR", "Failed to delete document");
  }
}

export function createQueryStream(
  query: string,
  documentIds?: string[],
  topK?: number,
): { response: Promise<Response>; abort: AbortController } {
  const abort = new AbortController();
  const response = fetch(`${BASE_URL}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      query,
      document_ids: documentIds,
      top_k: topK,
    }),
    signal: abort.signal,
  });
  return { response, abort };
}

export { ApiClientError };
