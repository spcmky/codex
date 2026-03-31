# ADR-004: 3-Layer SSE Streaming Architecture

## Status

Accepted

## Context

RAG responses from large language models can take 5-30 seconds to generate fully. Users waiting for a complete response see a blank screen with a spinner, which feels unresponsive. The UX expectation (set by ChatGPT, etc.) is that tokens appear incrementally as they are generated.

The options for delivering incremental responses:

1. **Polling** -- Client polls a status endpoint. Simple, but introduces latency (poll interval) and wasted requests.
2. **WebSockets** -- Full-duplex, low latency. But adds connection management complexity, is harder to load-balance, and is overkill for a unidirectional token stream.
3. **Server-Sent Events (SSE)** -- Unidirectional server-to-client stream over a standard HTTP response. Works with existing HTTP infrastructure and is simple to consume.

## Decision

We implement a 3-layer SSE streaming architecture:

1. **Anthropic SDK layer** -- `client.messages.stream()` yields `content_block_delta` events as the model generates tokens.
2. **FastAPI layer** -- An async generator consumes SDK events and emits structured JSON objects (`{"type": "token", "data": "..."}`) as SSE `data:` lines via `StreamingResponse`.
3. **React layer** -- The frontend issues a `POST` request via `fetch()`, reads the response body as a `ReadableStream`, parses each SSE frame from the text chunks, and updates the UI incrementally. This approach is used instead of the browser `EventSource` API because `EventSource` only supports GET requests and cannot send a JSON request body.

The protocol defines five event types: `sources` (emitted first with retrieved chunk metadata), `token` (incremental text), `metadata` (usage stats after completion), `warning` (prompt guard notices), and `error` (pipeline failures). A `[DONE]` sentinel terminates the stream.

Response headers include `Cache-Control: no-cache`, `Connection: keep-alive`, and `X-Accel-Buffering: no` to prevent proxy buffering.

## Consequences

**Benefits:**

- **Time to first token** -- Users see source cards immediately and the first generated token within 1-2 seconds, rather than waiting for the full response.
- **Standard HTTP** -- No WebSocket upgrade negotiation. Works behind reverse proxies, CDNs, and load balancers without special configuration (assuming buffering is disabled).
- **Structured protocol** -- The typed event system (`sources`, `token`, `metadata`) gives the frontend enough information to render a rich UI: source cards, streaming text, and usage stats, all from a single request.
- **Error handling** -- Errors can be sent at any point in the stream, allowing the frontend to show partial results plus an error message rather than losing everything.

**Tradeoffs:**

- **Three layers of async generators** -- Debugging a streaming issue requires tracing through the SDK event loop, the FastAPI generator, and the frontend event handler. Structured logging at each layer mitigates this.
- **No backpressure** -- SSE has no built-in mechanism for the client to signal the server to slow down. In practice this is not an issue because LLM token generation is the bottleneck, not network delivery.
- **Connection limits** -- Browsers limit concurrent SSE connections per domain (typically 6). For a single-user application this is irrelevant; for multi-tenant deployment, HTTP/2 multiplexing resolves it.
- **No bidirectional communication** -- If we needed to cancel a generation mid-stream from the client side, we would need a separate cancel endpoint. SSE is send-only from the server.
