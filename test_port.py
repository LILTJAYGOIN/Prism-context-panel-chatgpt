import json
import unittest

from starlette.testclient import TestClient
from panel import codex_snapshot, widget
from server import MIME, URI, server


class PortTests(unittest.TestCase):
    def test_inline_initial_data_round_trip(self):
        data = {"source": "$1 $& </script> 中文", "used": 20, "capacity": 100}
        html = widget(data)
        literal = html.split("const initial = ", 1)[1].split(";\n", 1)[0]
        self.assertNotIn("<", literal)
        self.assertEqual(json.loads(literal), data)

    def test_latest_call_and_thread_filter(self):
        usage = {"total": {"totalTokens": 9000}, "last": {"totalTokens": 800},
                 "modelContextWindow": 2000}
        event = {"method": "thread/tokenUsage/updated",
                 "params": {"threadId": "A", "tokenUsage": usage}}
        self.assertIsNone(codex_snapshot(event, "B"))
        self.assertEqual(codex_snapshot(event, "A")["used"], 800)
        usage["last"]["totalTokens"] = 200
        self.assertEqual(codex_snapshot(event, "A")["used"], 200)
        usage["modelContextWindow"] = None
        self.assertIsNone(codex_snapshot(event, "A")["used"])

    def test_http_component(self):
        app = server.streamable_http_app(stateless_http=True, json_response=True)
        with TestClient(app, base_url="http://127.0.0.1:8765") as client:
            def call(method, params):
                response = client.post("/mcp", json={"jsonrpc":"2.0", "id":1,
                    "method":method, "params":params},
                    headers={"Accept":"application/json, text/event-stream"})
                response.raise_for_status()
                return response.json()["result"]

            init = call("initialize", {"protocolVersion":"2025-11-25",
                        "capabilities":{}, "clientInfo":{"name":"test","version":"1"}})
            self.assertIn("tools", init["capabilities"])
            tool, = call("tools/list", {})["tools"]
            self.assertEqual(tool["_meta"]["ui"]["resourceUri"], URI)
            resource, = call("resources/read", {"uri":URI})["contents"]
            self.assertEqual(resource["mimeType"], MIME)
            self.assertIn("function mountPhysicalWaterVial", resource["text"])
            for arguments, used in [({}, None), ({"used":0,"capacity":100}, 0),
                                    ({"used":50,"capacity":100}, 50)]:
                result = call("tools/call", {"name":tool["name"],"arguments":arguments})
                self.assertEqual(result["structuredContent"]["used"], used)
            invalid = call("tools/call", {"name":tool["name"],"arguments":{"used":50}})
            self.assertTrue(invalid["isError"])


if __name__ == "__main__":
    unittest.main()
