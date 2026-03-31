"use client";

import { Citation, QueryMetadata } from "@/lib/types";
import CitationCard from "./CitationCard";
import CostBadge from "./CostBadge";

interface StreamingAnswerProps {
  answer: string;
  sources: Citation[];
  metadata: QueryMetadata | null;
  loading: boolean;
  error: string | null;
}

export default function StreamingAnswer({
  answer,
  sources,
  metadata,
  loading,
  error,
}: StreamingAnswerProps) {
  if (error) {
    return (
      <div
        className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/20 dark:text-red-400"
        role="alert"
        aria-live="assertive"
        data-testid="query-error"
      >
        {error}
      </div>
    );
  }

  if (!answer && !loading) {
    return null;
  }

  return (
    <div className="space-y-4" data-testid="streaming-answer">
      <div className="rounded-lg border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800">
        <div className="prose prose-sm dark:prose-invert max-w-none whitespace-pre-wrap">
          {answer}
          {loading && (
            <span className="ml-1 inline-block h-4 w-1 animate-pulse bg-brand-500" />
          )}
        </div>
      </div>

      {metadata && (
        <div className="flex justify-end">
          <CostBadge metadata={metadata} />
        </div>
      )}

      {sources.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Sources
          </h4>
          <div className="grid gap-2 sm:grid-cols-2">
            {sources.map((source) => (
              <CitationCard key={source.index} citation={source} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
