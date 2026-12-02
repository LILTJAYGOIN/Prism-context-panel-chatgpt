"""Windows Edge integration test using an isolated file-based iframe host."""
import base64
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from panel import ROOT, snapshot, widget


class WidgetTests(unittest.TestCase):
    def test_embedded_panel(self):
        edge = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe"
        if not edge.is_file():
            self.skipTest("Requires Microsoft Edge on Windows")
        # Public getters are unavailable outside the frame. Inspect the real renderer
        # immediately after each tool notification, without replacing its draw logic.
        probe = """
        let previous;
        addEventListener("message", e => {
          if (e.source !== parent || e.data?.method !== "ui/notifications/tool-result") return;
          if (previous) {
            const start = vial.getDebugState().fill;
            vial.step(1/60);
            const next = vial.getDebugState().fill;
            for(let i=0;i<180;i++) vial.step(1/60);
            const mutations = new MutationObserver(()=>{});
            mutations.observe(document.querySelector(".hero"), {subtree:true,childList:true,attributes:true});
            for(let i=0;i<100;i++) render({...reading});
            const duplicateWrites = mutations.takeRecords().length;
            mutations.disconnect();
            parent.postMessage({check:{same:previous===vial,start,next,end:vial.getDebugState().fill,
              duplicateWrites,
              level:document.querySelector("#level").textContent,
              tokens:document.querySelector("#tokens").textContent}},"*");
            document.querySelector("footer a").click();
          }
          previous = vial;
        });
        """
        panel = widget().replace("</body>", "<script>" + probe + "</script></body>")
        encoded = base64.b64encode(panel.encode()).decode()
        host = """<meta charset=utf-8><iframe></iframe><output></output><script>
        const frame=document.querySelector("iframe");
        let observations={};
        onmessage=e=>{
          if(e.source!==frame.contentWindow) return;
          const m=e.data;
          const send=data=>e.source.postMessage({jsonrpc:"2.0",...data},"*");
          if(m.method==="ui/initialize") send({id:m.id,result:{hostCapabilities:{openLinks:{}}}});
          if(m.method==="ui/notifications/initialized") {
            for(const used of [25,75]) send({method:"ui/notifications/tool-result",
              params:{structuredContent:{used,capacity:100,source:"provided"}}});
          }
          if(m.method==="ui/notifications/size-changed") observations.height=m.params.height;
          if(m.method==="ui/open-link") observations.url=m.params.url;
          if(m.check) Object.assign(observations,m.check);
          document.querySelector("output").textContent=JSON.stringify(observations);
        };
        frame.srcdoc=new TextDecoder().decode(Uint8Array.from(atob("B64"),c=>c.charCodeAt(0)));
        </script>""".replace("B64", encoded)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            page = Path(folder) / "host.html"
            page.write_text(host, encoding="utf-8")
            result = subprocess.run([str(edge), "--headless", "--no-first-run",
                f"--user-data-dir={folder}/profile", "--dump-dom", "--virtual-time-budget=3000",
                page.as_uri()], capture_output=True, timeout=40, check=True)
        match = re.search(rb"<output>([^<]*)</output>", result.stdout)
        self.assertIsNotNone(match)
        seen = json.loads(match[1])
        self.assertTrue(seen["same"])
        self.assertEqual(seen["duplicateWrites"], 0)
        self.assertLess(seen["start"], seen["next"])
        self.assertLess(seen["next"], seen["end"])
        self.assertAlmostEqual(seen["end"], 0.75, places=4)
        self.assertEqual((seen["level"],seen["tokens"]), ("75%", "75 / 100 tokens"))
        self.assertGreater(seen["height"], 0)
        self.assertEqual(seen["url"], "https://github.com/LILTJAYGOIN/Prism-context-panel-chatgpt")

    def test_downloadable_preview(self):
        page = ROOT / "preview.html"
        html = page.read_text(encoding="utf-8")
        self.assertEqual(html, widget(snapshot(12500, 50000, "demo")))
        edge = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe"
        if not edge.is_file():
            self.skipTest("Requires Microsoft Edge on Windows")
        probe = """<script>
        const previewText = document.body.innerText.trim();
        document.body.dataset.previewClean = String(
          previewText === document.querySelector("main").innerText.trim() &&
          !previewText.includes("\uFFFD") && previewText.includes("上下文水瓶") &&
          previewText.includes("离线示例数据") && previewText.includes("25%"));
        </script>"""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
            copy = Path(temp) / "preview.html"
            copy.write_text(html.replace("</body>", probe + "</body>"), encoding="utf-8")
            result = subprocess.run([str(edge), "--headless", "--no-first-run",
                f"--user-data-dir={temp}/profile", "--dump-dom", copy.as_uri()],
                capture_output=True, timeout=40, check=True)
        self.assertIn(b'<body data-preview-clean="true">', result.stdout)
