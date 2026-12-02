"""Prism desktop port. GPL-3.0-only."""
import argparse
from functools import cache

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import StrictInt

from panel import snapshot, widget

URI = "ui://prism/context-vial-v1.html"
MIME = "text/html;profile=mcp-app"
server = MCPServer("Prism Context Vial")


@cache
def _empty_widget() -> str:
    return widget()


@server.resource(URI, mime_type=MIME)
def vial_resource() -> str:
    return _empty_widget()


@server.tool(
    meta={"ui": {"resourceUri": URI}, "openai/outputTemplate": URI},
    annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                idempotentHint=True, openWorldHint=False),
)
def prism_show_vial(used: StrictInt | None = None, capacity: StrictInt | None = None) -> CallToolResult:
    """显示上下文水瓶。仅在用户明确提供已用和容量 token 数时传入两个整数，否则留空。禁止估算。"""
    if used is None and capacity is None:
        data = snapshot(None, None, "unknown")
        label = "当前用量未知"
    else:
        data = snapshot(used, capacity, "provided")
        if data["used"] is None:
            raise ValueError("请同时提供非负已用量与正整数容量，或将两项留空。")
        label = f"提供的用量为 {used} / {capacity} tokens"
    return CallToolResult(content=[TextContent(type="text", text=label)], structured_content=data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stdio", action="store_true")
    args = parser.parse_args()
    if args.stdio:
        server.run("stdio")
    else:
        server.run("streamable-http", host="127.0.0.1", port=8765,
                   stateless_http=True, json_response=True)
