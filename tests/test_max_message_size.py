import pytest

from wslink.chunking import UnChunker, _encode_header
from wslink.protocol import DEFAULT_MAX_AUTHENTICATED_MSG_SIZE, WslinkHandler
from wslink.websocket import ServerProtocol

CLIENT_ID = "c1"


async def _authenticate(monkeypatch):
    protocol = ServerProtocol()
    handler = WslinkHandler(protocol)

    async def _send(*_args, **_kwargs):
        return None

    monkeypatch.setattr(handler, "sendWrappedMessage", _send)
    monkeypatch.setattr(handler, "sendWrappedError", _send)
    await handler.onConnect(None, CLIENT_ID)
    await handler.handleSystemMessage(
        f"system:{CLIENT_ID}:0",
        "wslink.hello",
        [{"secret": protocol.secret}],
        CLIENT_ID,
    )
    assert handler.isClientAuthenticated(CLIENT_ID)
    return handler.unchunkers[CLIENT_ID]


@pytest.mark.asyncio
async def test_authenticated_limit_defaults_to_4gb(monkeypatch):
    monkeypatch.delenv("WSLINK_MAX_AUTHENTICATED_MSG_SIZE", raising=False)
    unchunker = await _authenticate(monkeypatch)
    assert unchunker.max_message_size == DEFAULT_MAX_AUTHENTICATED_MSG_SIZE
    assert DEFAULT_MAX_AUTHENTICATED_MSG_SIZE == 4 * 1024 * 1024 * 1024


@pytest.mark.asyncio
async def test_authenticated_limit_from_environment(monkeypatch):
    monkeypatch.setenv("WSLINK_MAX_AUTHENTICATED_MSG_SIZE", "1024")
    unchunker = await _authenticate(monkeypatch)
    assert unchunker.max_message_size == 1024


def test_unchunker_refuses_a_header_above_the_limit():
    unchunker = UnChunker()
    unchunker.set_max_message_size(1024)
    with pytest.raises(ValueError, match="exceeds the allocation limit"):
        unchunker.process_chunk(_encode_header(1, 0, 1025))
    assert unchunker.pending_messages == {}
