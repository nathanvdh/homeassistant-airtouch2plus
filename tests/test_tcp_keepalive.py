"""TCP keepalive must be enabled on every new session (ported from nathanvdh 0.9.x)."""
import asyncio
import socket

import pytest

from airtouch2.common.NetClient import NetClient


@pytest.mark.asyncio
async def test_connect_enables_tcp_keepalive():
    async def server_session(reader, writer):
        try:
            await reader.read()
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(server_session, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]

    async def noop():
        pass

    client = NetClient("127.0.0.1", port, noop, noop)
    try:
        assert await client.connect()
        sock = client._writer.get_extra_info("socket")
        assert sock.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE) != 0
    finally:
        await client.stop()
        server.close()
        await server.wait_closed()
