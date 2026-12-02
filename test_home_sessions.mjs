import { test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";

const pageUrl = new URL("./home.html", import.meta.url).href;
const edge = process.env.EDGE_PATH || path.join(process.env["ProgramFiles(x86)"] || "", "Microsoft/Edge/Application/msedge.exe");

// DevTools pipe connects only to the headless browser started by this test.
test("offline home sessions", { timeout: 60000 }, async t => {
  const profile = await mkdtemp(path.join(tmpdir(), "prism-sessions-"));
  const browser = spawn(edge, ["--headless", "--disable-gpu", "--no-first-run",
    "--disable-background-timer-throttling", "--remote-debugging-pipe", "--user-data-dir=" + profile],
    { windowsHide: true, stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
  const pending = new Map();
  let seq = 0, buffer = "";
  browser.stdio[4].setEncoding("utf8");
  browser.stdio[4].on("data", chunk => {
    buffer += chunk;
    let end;
    while ((end = buffer.indexOf("\0")) >= 0) {
      const message = JSON.parse(buffer.slice(0, end));
      buffer = buffer.slice(end + 1);
      const request = pending.get(message.id);
      if (!request) continue;
      pending.delete(message.id);
      if (message.error) request.reject(Error(message.error.message));
      else request.resolve(message.result);
    }
  });
  function call(method, params = {}, sessionId) {
    const id = ++seq;
    return new Promise((resolve, reject) => {
      pending.set(id, {resolve, reject});
      browser.stdio[3].write(JSON.stringify({id, method, params, sessionId}) + "\0");
    });
  }
  async function tab(context) {
    const {targetId} = await call("Target.createTarget", {url: "about:blank", browserContextId: context});
    const {sessionId} = await call("Target.attachToTarget", {targetId, flatten: true});
    async function evaluate(expression) {
      const answer = await call("Runtime.evaluate", {expression, returnByValue: true, awaitPromise: true}, sessionId);
      if (answer.exceptionDetails) throw Error(answer.exceptionDetails.exception?.description || answer.exceptionDetails.text);
      return answer.result.value;
    }
    await call("Page.navigate", {url: pageUrl}, sessionId);
    await until(() => evaluate('document.readyState==="complete" && !!document.querySelector(".thread")'));
    return evaluate;
  }
  async function until(condition) {
    for (let n=0; n<100; n++) {
      if (await condition()) return;
      await new Promise(resolve => setTimeout(resolve, 40));
    }
    throw Error("Timed out waiting for the home page");
  }
  const context = async () => (await call("Target.createBrowserContext")).browserContextId;
  const send = text => '$("draft").value='+JSON.stringify(text)+';$("composer").requestSubmit()';
  const select = index => 'document.querySelectorAll(".thread")['+index+'].click()';
  const texts = 'Array.from($("conversation").querySelectorAll("p"),p=>p.textContent)';

  try {
    await once(browser, "spawn");
    await t.test("failed save keeps exact draft; retry commits once", async () => {
      const id=await context(), page=await tab(id);
      await page('window.originalSet=Storage.prototype.setItem; Storage.prototype.setItem=()=>{throw new DOMException("full","QuotaExceededError")}');
      await page(send("  retry me  "));
      assert.deepEqual(await page('[$("draft").value,$("saveError").hidden,$("conversation").hidden]'), ["  retry me  ",false,true]);
      await page('Storage.prototype.setItem=window.originalSet;$("composer").requestSubmit()');
      assert.deepEqual(await page('[$("draft").value,$("saveError").hidden]'), ["",true]);
      const reopened=await tab(id);
      await reopened('Array.from(document.querySelectorAll(".thread")).find(b=>b.title==="retry me").click()');
      assert.deepEqual(await reopened(texts), ["retry me"]);
    });

    await t.test("two pages concurrently append to a legacy thread and create distinct threads", async () => {
      const id=await context(), seed=await tab(id);
      await seed('localStorage.setItem("prism.studio.threads",JSON.stringify([{id:"old",group:"置顶",title:"legacy",messages:[{text:"before",model:"demo"}]}]))');
      const [a,b]=await Promise.all([tab(id),tab(id)]);
      await Promise.all([a(select(0)),b(select(0))]);
      await Promise.all([a(send("from A")),b(send("from B"))]);
      const expected=["before","from A","from B"];
      for (const page of [a,b]) await until(async () => JSON.stringify((await page(texts)).sort())===JSON.stringify(expected));
      await Promise.all([a('$("new").click()'),b('$("new").click()')]);
      await Promise.all([a(send("new A")),b(send("new B"))]);
      const reopened=await tab(id);
      for (const title of ["legacy","new A","new B"]) {
        await reopened('Array.from(document.querySelectorAll(".thread")).find(b=>b.title==='+JSON.stringify(title)+').click()');
        assert.deepEqual((await reopened(texts)).sort(), title==="legacy"?expected:[title]);
      }
    });

    await t.test("drafts follow their thread and the new-chat composer", async () => {
      const page=await tab(await context());
      await page('$("draft").value="new draft";'+select(0));
      assert.equal(await page('$("draft").value'),"");
      await page('$("draft").value="draft A";'+select(1));
      assert.equal(await page('$("draft").value'),"");
      await page('$("draft").value="draft B";'+select(0));
      assert.equal(await page('$("draft").value'),"draft A");
      await page('$("composer").requestSubmit();'+select(1));
      assert.equal(await page('$("draft").value'),"draft B");
      await page('$("new").click()');
      assert.equal(await page('$("draft").value'),"new draft");
      await page(select(0));
      assert.equal(await page('$("draft").value'),"");
      assert.equal((await page(texts)).at(-1),"draft A");
    });
  } finally {
    if (browser.pid && browser.exitCode === null) {
      const exited=once(browser,"exit");
      await call("Browser.close");
      await exited;
    }
    assert.equal(path.dirname(path.resolve(profile)),path.resolve(tmpdir()));
    assert.ok(path.basename(profile).startsWith("prism-sessions-"));
    await rm(profile,{recursive:true,force:true,maxRetries:5,retryDelay:100});
  }
});
