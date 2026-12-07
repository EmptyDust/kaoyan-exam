// Optional browser regression: install Playwright, then run
// node tests/annotations.browser.mjs. Uses its own headless browser and data.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtemp, mkdir, rm, symlink, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const { chromium } = createRequire(import.meta.url)("playwright");
const root = fileURLToPath(new URL("../", import.meta.url));
const temporary = await mkdtemp(path.join(tmpdir(), "exam-annotations-"));
const content = "第一段前面的文字与后面的文字保持连接，**这里是加粗文字**，*这里是斜体*，还有 `inline_code`。\n换行之后仍属于第一段，不能因为标注而出现新的段落或空行。\n\n第二段的前半部分用于跨段选中，后半部分仍应保持原有位置，不被拆开。\n\n- 列表第一项包含一整段说明文字，保留原来的缩进与换行。\n- 列表第二项保持列表结构。\n\n公式 $x^2+y^2=1$ 保留原来的上下标与对齐。\n\n```c\nint total = 0;\nfor (int i = 0; i < 3; i++) {\n    total += i;\n}\n```\n\n| 条件 | 结论 |\n| --- | --- |\n| 连续 | 可积 |\n\n最后一段检查下面的文字是否发生移动。";
const question = {
  id: "annotations-1", exam: { subject: "math1", paper: "Annotation fixture", section: "测试", question_number: 1 },
  score: 10, grading: { mode: "manual" }, rubric: [], answer: { reference: "fixture" }, explanation: "",
  prompt: { blocks: [{ type: "markdown", content }, { type: "choice", selection: "single", options: [
    { id: "A", content: "第一个选项保留排除按钮" }, { id: "B", content: "第二个选项保留排除按钮" }
  ] }] }
};
let server, browser;
try {
  await mkdir(path.join(temporary, "bank"));
  await mkdir(path.join(temporary, "sessions"));
  await symlink(path.join(root, "public"), path.join(temporary, "public"), "dir");
  await writeFile(path.join(temporary, "bank", "fixture.json"), JSON.stringify([
    question, { ...question, id: "annotations-2", exam: { ...question.exam, question_number: 2 } }
  ]));
  server = spawn(process.env.PYTHON || "python3", ["-u", "-c", `
import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('annotations_server',Path(sys.argv[1])/'server.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
s.ROOT=Path(sys.argv[2]);s.BANK=s.ROOT/'bank';s.SESSIONS=s.ROOT/'sessions';s.STUDY_STATE_FILE=s.ROOT/'study-state.json'
s.Handler.log_message=lambda *args:None
http=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
s.PORT=http.server_port
print('http://127.0.0.1:'+str(http.server_port),flush=True)
http.serve_forever()
`, root, temporary], { stdio: ["ignore", "pipe", "inherit"] });
  const url = await new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error("Fixture server did not start")), 10000);
    server.once("error", error => { clearTimeout(timeout); reject(error); });
    server.stdout.once("data", chunk => { clearTimeout(timeout); resolve(chunk.toString().trim()); });
  });
  browser = await chromium.launch({ headless: true, executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH || undefined });
  for (const fallback of [false, true]) {
    const context = await browser.newContext();
    await context.route("https://fonts.googleapis.com/**", route => route.abort());
    if (fallback) await context.addInitScript(() => { Object.defineProperty(window.CSS, "highlights", { value: undefined }); });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(url);
    await page.waitForFunction(() => document.querySelector("#question-body .option"), null, { timeout: 10000 }).catch(async error => {
      throw new Error(`${error.message}\nBrowser errors: ${errors.join("; ")}\n${await page.locator("body").textContent()}`);
    });
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => {
      window.measureAnnotationLayout = () => {
        const body = document.querySelector("#question-body"), base = body.getBoundingClientRect();
        const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
        const characters = [];
        while (walker.nextNode()) {
          const node = walker.currentNode;
          for (let i = 0; i < node.length; i++) {
            const range = document.createRange();
            range.setStart(node, i); range.setEnd(node, i + 1);
            characters.push([...range.getClientRects()].map(rect => [rect.x - base.x, rect.y - base.y, rect.width, rect.height]));
          }
        }
        return { text: body.textContent, height: base.height, characters,
          blocks: [...body.querySelectorAll("p,li,pre,code,table,tr,th,td,strong,em,br,.katex")].map(node => node.tagName) };
      };
      window.selectAnnotation = scenario => {
        const body = document.querySelector("#question-body"), paragraphs = body.querySelectorAll(".markdown-content > p");
        const range = document.createRange();
        if (scenario === "paragraphs" || scenario === "overlap") {
          range.setStart(paragraphs[0].firstChild, 5); range.setEnd(paragraphs[1].firstChild, 12);
        } else if (scenario === "line-break") {
          range.setStart(paragraphs[0].firstChild, 3); range.setEnd(paragraphs[0].lastChild, 14);
        } else if (scenario === "list") {
          const list = body.querySelectorAll("li");
          range.setStart(list[0].firstChild, 4); range.setEnd(list[1].firstChild, 8);
        } else if (scenario === "code") {
          const code = body.querySelector("pre code").firstChild;
          range.setStart(code, 5); range.setEnd(code, code.length - 5);
        } else if (scenario === "table") {
          const cells = body.querySelectorAll("td");
          range.setStart(cells[0].firstChild, 1); range.setEnd(cells[1].firstChild, 1);
        } else if (scenario === "options") {
          const options = body.querySelectorAll(".option-content");
          range.selectNodeContents(body);
          range.setStart(options[0].firstChild.firstChild, 0);
          range.setEnd(options[1].lastChild, options[1].lastChild.length);
        } else if (scenario === "overlap-second") {
          range.setStart(paragraphs[0].firstChild, 2); range.setEnd(paragraphs[1].lastChild, 5);
        } else {
          range.selectNodeContents(paragraphs[2]);
        }
        const selection = getSelection(); selection.removeAllRanges(); selection.addRange(range);
        captureAnnotationSelection();
      };
    });
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 });
      for (const theme of ["light", "dark"]) {
        await page.evaluate(value => { document.documentElement.dataset.theme = value; }, theme);
        for (const scenario of ["paragraphs", "line-break", "list", "formula", "code", "table", "options", "overlap"]) {
          for (const style of ["highlight", "underline"]) {
            const label = `${fallback ? "fallback" : "native"}/${width}/${theme}/${scenario}/${style}`;
            await page.evaluate(() => { state.session.responses[q().id] = { ...responseFor(q()), annotations: [] }; renderQuestion(); });
            const before = await page.evaluate(() => window.measureAnnotationLayout());
            await page.evaluate(value => window.selectAnnotation(value), scenario);
            await page.locator(`#annotation-${style}`).click();
            if (scenario === "overlap") {
              await page.evaluate(() => window.selectAnnotation("overlap-second"));
              await page.locator(style === "highlight" ? "#annotation-underline" : "#annotation-highlight").click();
            }
            const after = await page.evaluate(() => window.measureAnnotationLayout());
            assert.equal(after.text, before.text, label);
            assert.equal(after.height, before.height, label);
            assert.deepEqual(after.blocks, before.blocks, label);
            assert.equal(after.characters.length, before.characters.length, label);
            before.characters.forEach((rects, i) => {
              assert.equal(after.characters[i].length, rects.length, `${label}: character ${i} split`);
              rects.forEach((rect, j) => rect.forEach((n, k) => {
                assert.ok(Math.abs(n - after.characters[i][j][k]) < 0.05, `${label}: moved character ${i}`);
              }));
            });
            await page.evaluate(() => flushPendingSaves());
            await page.locator("#next-question").click();
            await page.locator("#prev-question").click();
            assert.equal((await page.evaluate(() => window.measureAnnotationLayout())).height, before.height, `${label}: restore`);
            await page.locator("#annotation-clear-all").click();
            assert.equal(await page.evaluate(() => annotationsFor().length), 0, `${label}: clear`);
          }
        }
      }
    }
    await page.evaluate(() => window.selectAnnotation("paragraphs"));
    await page.locator("#annotation-highlight").click();
    await page.evaluate(() => flushPendingSaves());
    await page.reload();
    await page.waitForFunction(() => document.querySelector("#annotation-status").textContent.includes("1 处标注"));
    await page.locator("#annotation-clear-all").click();
    assert.deepEqual(errors, []);
    await context.close();
  }
  console.log("Passed: 128 layout cases in isolated headless Chromium; saved annotations, restore, reload and clearing.");
} finally {
  await browser?.close();
  if (server && server.exitCode === null) { server.kill(); await once(server, "exit"); }
  await rm(temporary, { recursive: true, force: true });
}
