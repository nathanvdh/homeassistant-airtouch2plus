import unittest
from unittest.mock import AsyncMock, MagicMock

from airtouch2.common.NetClient import NetClient


class _StubMessage:
    def to_bytes(self) -> bytes:
        return b"\x00"


class TestNetClientSocketErrors(unittest.IsolatedAsyncioTestCase):
    """Regression tests for the 2026-07-22 zombie-client bug.

    When the controller drops off WiFi mid-connection, reads/writes fail with
    OSError [Errno 113] Host is unreachable - NOT ConnectionResetError. Any
    socket-level OSError must be treated as connection loss.

    Since v0.5.0 (slippery-carrot's rewrite) a failed read or write raises
    ConnectionError and the read supervisor alone reconnects; a failed command
    is never re-sent. End-to-end recovery is covered in tests/test_tcp_lifecycle.py.
    """

    def _client(self) -> NetClient:
        return NetClient("localhost", 9200, AsyncMock(), AsyncMock())

    async def test_read_bytes_treats_host_unreachable_as_connection_loss(self):
        client = self._client()
        client._reader = MagicMock()
        client._reader.readexactly = AsyncMock(
            side_effect=OSError(113, "Host is unreachable"))

        with self.assertRaises(ConnectionError):
            await client.read_bytes(1)

    async def test_send_on_host_unreachable_raises_and_closes_session(self):
        client = self._client()
        dead_writer = MagicMock()
        dead_writer.is_closing = MagicMock(return_value=False)
        dead_writer.drain = AsyncMock(
            side_effect=OSError(113, "Host is unreachable"))
        dead_writer.wait_closed = AsyncMock()
        client._writer = dead_writer
        client._reader = MagicMock()

        with self.assertRaisesRegex(ConnectionError, "not retried"):
            await client.send(_StubMessage())

        dead_writer.close.assert_called_once()
        self.assertIsNone(client._writer)
