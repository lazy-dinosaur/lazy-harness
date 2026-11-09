import { expect, test } from "bun:test";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
const sdkPath = "/home/lazydino/.npm-global/lib/node_modules/@earendil-works/pi-coding-agent/dist/index.js";

const extensionPath = resolve(import.meta.dir, "knowledge.ts");
const repoRoot = resolve(import.meta.dir, "../../..");
const medCwd = repoRoot; // G16: never load another host's project resources
const expectedTools = [
  "knowledge_search",
  "knowledge_brief",
  "knowledge_more",
  "knowledge_status",
  "knowledge_record",
];

test("knowledge.ts parses as a TypeScript extension", () => {
  const source = readFileSync(extensionPath, "utf8");
  const js = new Bun.Transpiler({ loader: "ts" }).transformSync(source);
  expect(js.length).toBeGreaterThan(0);
  expect(source).toContain('subject_type: lits(["기능", "화면", "API", "데이터", "규칙/정책", "작업 흐름", "외부 연동"])');
  expect(source).toContain("subject_description: Type.String");
});

test("Pi SDK DefaultResourceLoader registers the public knowledge read tools", async () => {
  const outputRoot = mkdtempSync(join(repoRoot, ".local", "pi-sdk-extension-loader-test-"));
  const agentDir = join(outputRoot, "agent");
  mkdirSync(agentDir, { recursive: true });

  const { createAgentSession, DefaultResourceLoader, SessionManager } = await import(sdkPath);
  const resourceLoader = new DefaultResourceLoader({
    cwd: medCwd,
    agentDir,
    additionalExtensionPaths: [extensionPath],
  });
  await resourceLoader.reload();

  const errors = resourceLoader.getExtensions().errors.map((error: unknown) => String(error));
  expect(errors).toEqual([]);

  const { session } = await createAgentSession({
    cwd: medCwd,
    agentDir,
    resourceLoader,
    sessionManager: SessionManager.inMemory(medCwd),
  });

  try {
    const allKnowledgeTools = session
      .getAllTools()
      .map((tool) => tool.name)
      .filter((name) => name.startsWith("knowledge_"))
      .sort();
    const activeKnowledgeTools = session
      .getActiveToolNames()
      .filter((name) => name.startsWith("knowledge_"))
      .sort();

    for (const name of expectedTools) {
      expect(allKnowledgeTools).toContain(name);
      expect(activeKnowledgeTools).toContain(name);
    }
    expect(new Set(expectedTools).size).toBe(expectedTools.length);

    writeFileSync(
      join(outputRoot, "registration-summary.json"),
      `${JSON.stringify({ cwd: medCwd, extensionPath, expectedTools, allKnowledgeTools, activeKnowledgeTools }, null, 2)}\n`,
    );
  } finally {
    session.dispose();
  }
});
