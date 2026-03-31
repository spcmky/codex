import { Citation } from "@/lib/types";

interface CitationCardProps {
  citation: Citation;
}

export default function CitationCard({ citation }: CitationCardProps) {
  return (
    <div
      className="rounded-lg border border-gray-200 bg-gray-50 p-3 dark:border-gray-700 dark:bg-gray-800/50"
      data-testid="citation-card"
    >
      <div className="mb-1 flex items-center gap-2">
        <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
          {citation.index}
        </span>
        <span className="text-sm font-medium text-gray-900 dark:text-gray-100">
          {citation.document_name}
        </span>
        <span className="text-xs text-gray-500 dark:text-gray-400">
          p. {citation.page_numbers}
        </span>
      </div>
      <p className="text-xs leading-relaxed text-gray-600 dark:text-gray-400">
        {citation.text_preview}
      </p>
    </div>
  );
}
