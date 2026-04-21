import grpc.aio
import logging
from config.constants import GRPC_KEEPALIVE_TIME_MS,GRPC_KEEPALIVE_TIMEOUT_MS,GRPC_MAX_SEND_MESSAGE_LENGTH,GRPC_MAX_RECEIVE_MESSAGE_LENGTH
logger = logging.getLogger(__name__)


class GrpcChannelPool:
    """
   GrpcChannelPool is a singleton utility class responsible for managing and
    reusing gRPC channels across the application.

    Purpose:
    - Avoids creating a new gRPC channel for every request
    - Reduces connection handshake overhead
    - Improves performance and resource utilization

    How it works:
    - Maintains an internal dictionary mapping addresses to active channels
    - Creates a new channel only if one does not already exist for the address
    - Reuses existing channels for subsequent requests

    Configuration:
    - Uses configurable gRPC options such as keepalive settings and
      message size limits to ensure stable and efficient communication

    Methods:
    - get_channel(address): Returns an existing channel or creates a new one
    - close_all(): Gracefully closes all active channels and clears the pool

    Notes:
    - Designed as a singleton and should be imported as a shared instance
    - Works with grpc.aio for asynchronous communication
    """
    def __init__(self):
        self._channels: dict[str, grpc.aio.Channel] = {}

    async def get_channel(self, address: str) -> grpc.aio.Channel:
        if address not in self._channels:
            self._channels[address] = grpc.aio.insecure_channel(
                address,
                options=[
                    ("grpc.keepalive_time_ms", GRPC_KEEPALIVE_TIME_MS),
                    ("grpc.keepalive_timeout_ms", GRPC_KEEPALIVE_TIMEOUT_MS),
                    ("grpc.max_send_message_length",   GRPC_MAX_SEND_MESSAGE_LENGTH),
                    ("grpc.max_receive_message_length",GRPC_MAX_RECEIVE_MESSAGE_LENGTH),
                ]
            )
            logger.info(f"✅ New gRPC channel created for {address}")
        return self._channels[address]

    async def close_all(self):
        for address, channel in self._channels.items():
            try:
                await channel.close()
                logger.info(f"🔒 gRPC channel closed: {address}")
            except Exception as e:
                logger.warning(f"⚠️ Error closing channel {address}: {e}")
        self._channels.clear()


# ✅ Singleton — import and use across all clients
channel_pool = GrpcChannelPool()