"""Tests to verify the agent module."""

import asyncio
import unittest

from aiohttp import web
from aiohttp.test_utils import TestServer

from agent import AgentConnectionError, AgentError
from agent import a

STATUS = {
    "armed": True,
    "devices": 0,
    "unique": "c0715bba-c2d0-48ef-9e3e-bc81c9ea4447",
    "name": "Agent DVR",
    "version": "8.2.5.0",
    "remoteAccess": False,
}


class TestAgent(unittest.TestCase):
    """Tests to verify the Agent class."""

    def test_build_server_url_no_trailing_slash(self):
        """Verifies that a trailing slash is added to server_url."""
        host = 'http://agent.com:8090'
        self.assertEqual(
            'http://agent.com:8090/',
            a.Agent._build_server_url(host)
        )

    def test_build_server_url_trailing_slash(self):
        """Verifies that server_url is unchanged when it ends in a slash."""
        host = 'http://agent.com:8090/agent/'
        self.assertEqual(
            'http://agent.com:8090/agent/',
            a.Agent._build_server_url(host)
        )


class TestAgentServer(unittest.IsolatedAsyncioTestCase):
    """Tests against a local server that answers like Agent DVR."""

    async def _client(self, response=None, handler=None):
        if handler is None:
            async def handler(request):
                return web.json_response(response)

        app = web.Application()
        app.router.add_get("/command.cgi", handler)
        server = TestServer(app)
        await server.start_server()
        self.addAsyncCleanup(server.close)
        client = a.Agent(str(server.make_url("/")))
        self.addAsyncCleanup(client.close)
        return client

    async def test_available_after_status(self):
        """Verifies the server is available once its status is read."""
        client = await self._client(STATUS)
        self.assertFalse(client.is_available)

        await client.update()

        self.assertTrue(client.is_available)
        self.assertEqual(STATUS["unique"], client.unique)
        self.assertEqual("Agent DVR", client.name)

    async def test_not_available_when_refused(self):
        """Verifies a server that refuses the request isn't available."""
        client = await self._client({"error": "This server is protected"})

        with self.assertRaises(AgentError):
            await client.update()

        self.assertFalse(client.is_available)

    async def test_timeout_while_reading_body(self):
        """Verifies a server that stalls mid-response times out."""
        async def stall(request):
            response = web.StreamResponse(
                headers={"Content-Type": "application/json"}
            )
            await response.prepare(request)
            await response.write(b'{"armed": ')
            await asyncio.sleep(5)
            return response

        client = await self._client(handler=stall)

        with self.assertRaises(AgentConnectionError):
            await client._agent_request(
                'get', 'command.cgi?cmd=getStatus', timeout=0.5
            )
        self.assertFalse(client.is_available)

    async def test_profile_name_is_encoded(self):
        """Verifies profile names reach the server intact."""
        received = []

        async def handler(request):
            received.append(request.query.get("name"))
            return web.json_response({})

        client = await self._client(handler=handler)

        await client.set_active_profile("Night & Day+1")

        self.assertEqual(["Night & Day+1"], received)
