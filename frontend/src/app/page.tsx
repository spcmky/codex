"use client";

import { useCallback } from "react";
import DocumentUpload from "@/components/DocumentUpload";
import DocumentList from "@/components/DocumentList";
import QueryInput from "@/components/QueryInput";
import StreamingAnswer from "@/components/StreamingAnswer";
import { useDocuments } from "@/hooks/useDocuments";
import { useStreamingQuery } from "@/hooks/useStreamingQuery";

export default function Home() {
  const docs = useDocuments();
  const query = useStreamingQuery();

  const handleQuerySubmit = useCallback(
    (q: string) => query.submit(q),
    [query.submit],
  );

  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <header className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight text-gray-900 dark:text-white">
          Codex
        </h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Upload PDFs, ask questions, get cited answers
        </p>
      </header>

      <div className="space-y-8">
        <section>
          <DocumentUpload onUpload={docs.upload} progress={docs.uploadProgress} />
          {docs.error && (
            <p className="mt-2 text-sm text-red-600 dark:text-red-400">
              {docs.error}
            </p>
          )}
        </section>

        <section>
          <DocumentList
            documents={docs.documents}
            loading={docs.loading}
            onDelete={docs.remove}
          />
        </section>

        <section className="space-y-4">
          <QueryInput
            onSubmit={handleQuerySubmit}
            loading={query.loading}
            onCancel={query.cancel}
          />
          <StreamingAnswer
            answer={query.answer}
            sources={query.sources}
            metadata={query.metadata}
            loading={query.loading}
            error={query.error}
          />
        </section>
      </div>
    </main>
  );
}
