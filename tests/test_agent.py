"""Tests to verify the agent module."""

import unittest

from aiohttp import web
from aiohttp.test_utils import TestServer

from agent import AgentError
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

    async def _client(self, response):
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
