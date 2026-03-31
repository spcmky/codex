"use client";

import { useState } from "react";

interface QueryInputProps {
  onSubmit: (query: string) => void;
  loading: boolean;
  onCancel: () => void;
}

export default function QueryInput({ onSubmit, loading, onCancel }: QueryInputProps) {
  const [query, setQuery] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || loading) return;
    onSubmit(trimmed);
  };

  return (
    <form onSubmit={handleSubmit} className="flex gap-2" data-testid="query-form">
      <input
        type="text"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Ask a question about your documents..."
        aria-label="Ask a question about your documents"
        className="flex-1 rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm text-gray-900 placeholder-gray-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 dark:border-gray-600 dark:bg-gray-800 dark:text-gray-100 dark:placeholder-gray-500"
        disabled={loading}
        data-testid="query-input"
      />
      {loading ? (
        <button
          type="button"
          onClick={onCancel}
          className="rounded-lg bg-gray-500 px-5 py-2.5 text-sm font-medium text-white hover:bg-gray-600"
          data-testid="cancel-btn"
        >
          Cancel
        </button>
      ) : (
        <button
          type="submit"
          disabled={!query.trim()}
          className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
          data-testid="submit-btn"
        >
          Ask
        </button>
      )}
    </form>
  );
}
