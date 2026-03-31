"use client";

import { useCallback, useRef, useState } from "react";
import { createQueryStream } from "@/lib/api";
import { Citation, QueryMetadata, SSEFrame } from "@/lib/types";

export interface UseStreamingQueryReturn {
  answer: string;
  sources: Citation[];
  metadata: QueryMetadata | null;
  loading: boolean;
  error: string | null;
  submit: (query: string, documentIds?: string[]) => void;
  cancel: () => void;
}

function parseSSELine(line: string): SSEFrame | null {
  if (!line.startsWith("data: ")) return null;
  const payload = line.slice(6);
  if (payload === "[DONE]") return { type: "done" };

  try {
    const parsed = JSON.parse(payload);
    return parsed as SSEFrame;
  } catch {
    return null;
  }
}

export function useStreamingQuery(): UseStreamingQueryReturn {
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<Citation[]>([]);
  const [metadata, setMetadata] = useState<QueryMetadata | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const cancel = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setLoading(false);
  }, []);

  const submit = useCallback(
    (query: string, documentIds?: string[]) => {
      cancel();
      setAnswer("");
      setSources([]);
      setMetadata(null);
      setError(null);
      setLoading(true);

      const { response, abort } = createQueryStream(query, documentIds);
      abortRef.current = abort;

      (async () => {
        try {
          const res = await response;
          if (!res.ok) {
            let message = `Query failed (${res.status})`;
            try {
              const body = await res.json();
              message = body.detail?.message || message;
            } catch {
              // not JSON
            }
            setError(message);
            setLoading(false);
            return;
          }

          const reader = res.body?.getReader();
          if (!reader) {
            setError("No response stream available");
            setLoading(false);
            return;
          }

          const decoder = new TextDecoder();
          let buffer = "";

          while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() || "";

            for (const line of lines) {
              const trimmed = line.trim();
              if (!trimmed) continue;

              const frame = parseSSELine(trimmed);
              if (!frame) continue;

              switch (frame.type) {
                case "token":
                  setAnswer((prev) => prev + frame.data);
                  break;
                case "sources":
                  setSources(frame.data);
                  break;
                case "metadata":
                  setMetadata(frame.data);
                  break;
                case "error":
                  setError(frame.data.message);
                  break;
                case "done":
                  break;
              }
            }
          }
        } catch (err) {
          if ((err as Error).name !== "AbortError") {
            setError(err instanceof Error ? err.message : "Query failed");
          }
        } finally {
          setLoading(false);
          abortRef.current = null;
        }
      })();
    },
    [cancel],
  );

  return { answer, sources, metadata, loading, error, submit, cancel };
}
