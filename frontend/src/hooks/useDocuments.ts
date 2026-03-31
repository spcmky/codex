"use client";

import { useCallback, useEffect, useState } from "react";
import {
  deleteDocument as apiDelete,
  fetchDocuments,
  uploadDocument as apiUpload,
} from "@/lib/api";
import { Document } from "@/lib/types";

export interface UseDocumentsReturn {
  documents: Document[];
  loading: boolean;
  error: string | null;
  uploadProgress: number | null;
  refresh: () => Promise<void>;
  upload: (file: File) => Promise<void>;
  remove: (ids: string[]) => Promise<void>;
}

export function useDocuments(): UseDocumentsReturn {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);

  const refresh = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetchDocuments();
      setDocuments(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    } finally {
      setLoading(false);
    }
  }, []);

  const upload = useCallback(
    async (file: File) => {
      try {
        setError(null);
        setUploadProgress(0);
        const { promise } = apiUpload(file, (pct) => setUploadProgress(pct));
        await promise;
        setUploadProgress(null);
        await refresh();
      } catch (err) {
        setUploadProgress(null);
        setError(err instanceof Error ? err.message : "Upload failed");
      }
    },
    [refresh],
  );

  const remove = useCallback(
    async (ids: string[]) => {
      try {
        setError(null);
        await Promise.all(ids.map((id) => apiDelete(id)));
        await refresh();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Delete failed");
      }
    },
    [refresh],
  );

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { documents, loading, error, uploadProgress, refresh, upload, remove };
}
