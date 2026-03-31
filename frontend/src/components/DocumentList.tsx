"use client";

import { useEffect, useState } from "react";
import { Document } from "@/lib/types";

interface DocumentListProps {
  documents: Document[];
  loading: boolean;
  onDelete: (ids: string[]) => Promise<void>;
}

export default function DocumentList({ documents, loading, onDelete }: DocumentListProps) {
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Clear selection when the documents list changes
  useEffect(() => {
    setSelected(new Set());
  }, [documents]);

  const toggleSelect = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const handleDelete = async () => {
    if (selected.size === 0) return;
    setDeleting(true);
    setError(null);
    try {
      await onDelete(Array.from(selected));
      setSelected(new Set());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete documents");
    } finally {
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="animate-pulse space-y-2" data-testid="doc-list-loading">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-12 rounded bg-gray-200 dark:bg-gray-700" />
        ))}
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <p className="py-6 text-center text-sm text-gray-500 dark:text-gray-400" data-testid="doc-list-empty">
        No documents uploaded yet
      </p>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300">
          {documents.length} document{documents.length !== 1 ? "s" : ""}
        </h3>
        {selected.size > 0 && (
          <button
            onClick={handleDelete}
            disabled={deleting}
            className="rounded bg-red-600 px-3 py-1 text-xs font-medium text-white hover:bg-red-700 disabled:opacity-50"
            data-testid="delete-btn"
          >
            {deleting ? "Deleting..." : `Delete (${selected.size})`}
          </button>
        )}
      </div>

      {error && (
        <p className="text-sm text-red-600 dark:text-red-400" role="alert" data-testid="delete-error">
          {error}
        </p>
      )}

      <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 dark:divide-gray-700 dark:border-gray-700" data-testid="doc-list">
        {documents.map((doc) => (
          <li
            key={doc.id}
            className="flex items-center gap-3 px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-800/50"
          >
            <input
              type="checkbox"
              checked={selected.has(doc.id)}
              onChange={() => toggleSelect(doc.id)}
              className="h-4 w-4 rounded border-gray-300 text-brand-600"
              aria-label={`Select ${doc.name}`}
            />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-gray-900 dark:text-gray-100">
                {doc.name}
              </p>
              <p className="text-xs text-gray-500 dark:text-gray-400">
                {doc.page_count} page{doc.page_count !== 1 ? "s" : ""} / {doc.chunk_count} chunk{doc.chunk_count !== 1 ? "s" : ""}
              </p>
            </div>
            <span className="inline-flex items-center rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-700 dark:bg-green-900/30 dark:text-green-400">
              Ready
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
