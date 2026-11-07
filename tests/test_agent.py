"""Tests to verify the agent module."""

import unittest

from agent import a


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
