import { afterEach, describe, expect, it, vi } from "vitest";
import { streamChat } from "./api";
import type { StreamEvent } from "../types";

/** Build a fetch Response whose body streams the given chunks as SSE text. */
function sseResponse(chunks: string[]): Response {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      const enc = new TextEncoder();
      for (const c of chunks) controller.enqueue(enc.encode(c));
      controller.close();
    },
  });
  return new Response(body, {
    status: 200,
    headers: { "content-type": "text/event-stream" },
  });
}

afterEach(() => vi.restoreAllMocks());

describe("streamChat SSE parser", () => {
  it("yields meta -> token* -> done, even across split frames", async () => {
    // The done frame is deliberately split across two network chunks to prove
    // the buffer reassembles frames that don't arrive whole.
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      sseResponse([
        'data: {"type":"meta","kind":"answer","session_id":"s1"}\n\n',
        'data: {"type":"token","text":"Log in"}\n\n',
        'data: {"type":"token","text":" then tap roaming"}\n\n',
        'data: {"type":"done","kind":"answer","confidence":1.0,',
        '"sources":[{"id":"FAQ-9","citation":"FAQ: Roaming"}],"escalation":null}\n\n',
      ]),
    );

    const events: StreamEvent[] = [];
    for await (const ev of streamChat("turn on roaming", null)) events.push(ev);

    expect(events.map((e) => e.type)).toEqual(["meta", "token", "token", "done"]);
    const done = events.at(-1)!;
    expect(done.type === "done" && done.sources[0].id).toBe("FAQ-9");
  });
});
