"""Use a loopback MCP server and synthetic vacancies. No credentials needed."""

import asyncio
import socket
import unittest
from unittest.mock import patch

import uvicorn
from mcp.server.mcpserver import MCPServer

from app.portal import request


class Transport(unittest.IsolatedAsyncioTestCase):
    async def test_search(self):
        calls = []
        server = MCPServer("synthetic")

        @server.tool()
        def search_jobs_by_keyword(keyword: str) -> dict:
            calls.append(keyword)
            return {"jobs": [{"title": "Junior", "url": "https://example.org/a"}]}

        @server.tool()
        def search_jobs_by_resume(resume_text: str) -> dict:
            calls.append(resume_text)
            return {"jobs": []}

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            http = uvicorn.Server(
                uvicorn.Config(server.streamable_http_app(), log_level="error")
            )
            task = asyncio.create_task(http.serve(sockets=[sock]))
            try:
                async with asyncio.timeout(8):
                    while not http.started:
                        if task.done():
                            await task
                        await asyncio.sleep(0.02)
                with patch(
                    "app.portal.endpoint", return_value=f"http://127.0.0.1:{port}/mcp"
                ):
                    self.assertEqual(len(await request("Python", {})), 1)
                    self.assertEqual(await request("", {"skills": ["SQL"]}), [])
                    self.assertEqual(calls, ["Python", "Skills: SQL"])
            finally:
                http.should_exit = True
                await task
