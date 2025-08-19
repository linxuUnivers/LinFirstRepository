import redis

from common.BaseWithLogger import BaseWithLogger
from config.config import get_config


class RedisClient(BaseWithLogger):
    def __init__(self):
        super().__init__(self.__class__.__name__)
        pool = redis.ConnectionPool(
            host=get_config('REDIS_HOST', 'localhost'),
            port=get_config('REDIS_PORT', 6379),
            db=get_config('REDIS_DB', 0),
            username=get_config('REDIS_USER', 'default'),
            password=get_config('REDIS_PWD', ''),
            decode_responses=True,
            max_connections=get_config('REDIS_MAX_CONNECTION', 36)
        )
        ssl = get_config('REDIS_SSL', 0)==1
        self.r = redis.Redis(connection_pool=pool, ssl=ssl)

    def get(self, key: str):
        try:
            value = self.r.get(key)
            if value is None:
                return "", False
            return value.__str__(), True
        except Exception as e:
            self.logger.warning(e)
            return "", False

    def setex(self, key: str, value: str, ex: int):
        # ex is seconds
        try:
            self.r.setex(key, ex, value)
        except Exception as e:
            self.logger.warning(e)


redis_client = RedisClient()


if __name__ == '__main__':
    cli = RedisClient()
    cli.setex('helo', 'no', 30)
    print(cli.get('helo'))
