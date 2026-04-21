import redis
from src.utils.logger import Logger

class RedisConnector:
    """
    Manages connections to Redis for Online Feature Serving.
    """
    
    def __init__(self, host='localhost', port=6379, db=0, password=None):
        self.host = host
        self.port = port
        self.db = db
        self.password = password
        self.client = None

    def connect(self):
        """Establishes connection to the Redis server."""
        try:
            if not self.client:
                self.client = redis.StrictRedis(
                    host=self.host,
                    port=self.port,
                    db=self.db,
                    password=self.password,
                    decode_responses=True
                )
                # Test connection
                self.client.ping()
                Logger.info(f"Connected to Redis at {self.host}:{self.port}")
            return self.client
        except Exception as e:
            Logger.error(f"Redis Connection Failed: {str(e)}")
            return None

    def set_feature(self, key, value, ttl=None):
        """Saves a feature value with an optional expiry time."""
        conn = self.connect()
        if conn:
            conn.set(key, value, ex=ttl)