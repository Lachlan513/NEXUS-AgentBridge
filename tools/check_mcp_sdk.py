"""Interoperability check: drive agentbridge-mcp with the official MCP Python SDK.

    python -m pip install mcp
    python tools/check_mcp_sdk.py

The SDK is a separate implementation of the protocol and validates every message.
"""
import asyncio
import importlib.metadata
import json
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    with tempfile.TemporaryDirectory() as temp:
        server = StdioServerParameters(command="agentbridge-mcp", args=["--db", str(Path(temp) / "ledger.db")])
        async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
            hello = (await session.initialize()).model_dump(by_alias=True)
            tools = (await session.list_tools()).tools
            claimed = await session.call_tool("claim_task", {"task": "sdk"})
            refused = await session.call_tool("claim_task", {"task": "sdk"})
            generation = json.loads(claimed.content[0].text)["generation"]
            finished = await session.call_tool("finish_task", {"task": "sdk", "generation": generation})
            flags = [r.model_dump(by_alias=True)["isError"] for r in (claimed, refused, finished)]
            assert flags == [False, True, False], flags
            print(json.dumps({"sdk": importlib.metadata.version("mcp"), "protocol": hello["protocolVersion"],
                              "server": hello["serverInfo"]["version"], "tools": len(tools), "passed": True}))


asyncio.run(main())
