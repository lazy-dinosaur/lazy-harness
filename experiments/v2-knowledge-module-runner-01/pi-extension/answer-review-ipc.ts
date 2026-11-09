import { spawn } from "node:child_process";
import type { Readable, Writable } from "node:stream";

// Capability supplied by trusted host startup, never a tool argument or serialized command.
export type HostAnswerReview = Readonly<{
  hostId: string; provider: string; model: string;
  complete?: (request: Record<string, unknown>, signal?: AbortSignal) => Promise<Record<string, unknown>>;
}>;

export function invokeReviewedSearch(cli: string, input: { host_id?: string }, cwd: string,
  policy: HostAnswerReview, signal?: AbortSignal): Promise<Record<string, unknown>> {
  if (input.host_id && input.host_id !== policy.hostId) return Promise.resolve({ ok: false, error: "ReviewHostMismatch" });
  return new Promise((resolve) => {
    const child = spawn("/usr/bin/python3", [cli, "search", "--answer-review-stdio", policy.hostId, policy.provider, policy.model],
      { cwd, stdio: ["pipe", "pipe", "ignore", "pipe", "pipe"] });
    const requests = child.stdio[3] as Readable;
    const replies = child.stdio[4] as Writable;
    // Decode across pipe chunk boundaries, including multibyte source quotes.
    requests.setEncoding("utf8"); child.stdout.setEncoding("utf8");
    const controller = new AbortController();
    let stdout = "", buffer = "", used = false, done = false, active: Promise<void> | undefined;
    const stop = () => { controller.abort(); child.kill("SIGKILL"); };
    const timer = setTimeout(stop, 180000);
    const finish = async (result: Record<string, unknown>) => {
      if (done) return;
      done = true; clearTimeout(timer); signal?.removeEventListener("abort", stop);
      controller.abort(); requests.destroy(); replies.destroy();
      await active;
      resolve(result);
    };
    signal?.addEventListener("abort", stop, { once: true });
    child.on("error", () => { void finish({ ok: false, error: "ReviewProcessUnavailable" }); });
    child.on("close", () => {
      let result: Record<string, unknown>;
      try { result = JSON.parse(stdout); } catch { result = { ok: false, error: "InvalidResponse" }; }
      void finish(result);
    });
    child.stdout.on("data", chunk => { stdout += chunk.toString(); if (Buffer.byteLength(stdout) > 8 * 1024 * 1024) stop(); });
    replies.on("error", stop);
    requests.on("error", stop);
    requests.on("data", chunk => {
      buffer += chunk.toString();
      if (Buffer.byteLength(buffer) > 512 * 1024) return stop();
      const end = buffer.indexOf("\n");
      if (end < 0) return;
      if (used || buffer.slice(end + 1)) return stop();
      used = true;
      const line = buffer.slice(0, end); buffer = "";
      active = (async () => {
        let result: Record<string, unknown> = { ok: false };
        try {
          const request = JSON.parse(line);
          if (request.schemaVersion !== "answer-review-json/1" || request.role !== "answer-review") throw Error("Invalid review role");
          result = await policy.complete?.(request, controller.signal) ?? result;
        } catch { /* Selected reviewer failure is data: Python keeps evidence deferred. */ }
        if (!done && !replies.destroyed) replies.end(JSON.stringify(result) + "\n");
      })();
    });
    child.stdin.on("error", stop);
    child.stdin.end(JSON.stringify({ ...input, host_id: policy.hostId }));
    if (signal?.aborted) stop();
  });
}
