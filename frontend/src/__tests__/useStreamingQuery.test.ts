import { renderHook, act } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { useStreamingQuery } from "@/hooks/useStreamingQuery";

function createMockStream(lines: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  const chunks = lines.map((line) => encoder.encode(line + "\n"));
  let index = 0;

  return new ReadableStream({
    pull(controller) {
      if (index < chunks.length) {
        controller.enqueue(chunks[index]);
        index++;
      } else {
        controller.close();
      }
    },
  });
}

describe("useStreamingQuery", () => {
  let fetchSpy: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    fetchSpy = vi.fn();
    globalThis.fetch = fetchSpy;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("streams tokens into answer", async () => {
    const stream = createMockStream([
      'data: {"type":"sources","data":[{"index":1,"document_name":"doc.pdf","page_numbers":"1-2","text_preview":"hello"}]}',
      'data: {"type":"token","data":"Hello"}',
      'data: {"type":"token","data":" World"}',
      'data: {"type":"metadata","data":{"input_tokens":100,"output_tokens":50,"model":"test-model","stop_reason":"end_turn"}}',
      "data: [DONE]",
    ]);

    fetchSpy.mockResolvedValue({
      ok: true,
      body: stream,
    });

    const { result } = renderHook(() => useStreamingQuery());

    await act(async () => {
      result.current.submit("test query");
      // Allow microtasks to flush
      await new Promise((r) => setTimeout(r, 50));
    });

    expect(result.current.answer).toBe("Hello World");
    expect(result.current.sources).toHaveLength(1);
    expect(result.current.sources[0].document_name).toBe("doc.pdf");
    expect(result.current.metadata?.input_tokens).toBe(100);
    expect(result.current.loading).toBe(false);
  });

  it("handles error responses", async () => {
    fetchSpy.mockResolvedValue({
      ok: false,
      status: 500,
      json: async () => ({ detail: { message: "Server error" } }),
    });

    const { result } = renderHook(() => useStreamingQuery());

    await act(async () => {
      result.current.submit("test query");
      await new Promise((r) => setTimeout(r, 50));
    });

    expect(result.current.error).toBe("Server error");
    expect(result.current.loading).toBe(false);
  });
});
