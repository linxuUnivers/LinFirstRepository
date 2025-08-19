from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session

from config.config import get_config


class DatabaseManager:
    def __init__(self, db_type='sqlite', db_name='database.db',
                 username=None, password=None, host=None, port=None,
                 pool_size=5, pool_recycle=3600, echo=False):
        self.db_type = db_type
        self.db_name = db_name
        self.username = username
        self.password = password
        self.host = host
        self.port = port
        self.pool_size = pool_size
        self.pool_recycle = pool_recycle
        self.echo = echo

        self.engine = None
        self.Session = None
        self._init_db()

    def _init_db(self):
        if self.db_type == 'sqlite':
            db_url = f'sqlite:///{self.db_name}'
        elif self.db_type == 'mysql':
            if not all([self.username, self.password, self.host, self.db_name]):
                raise ValueError("username, password, host and db_name should be provided")
            port = f':{self.port}' if self.port else ''
            # self.password = self.password.replace('@', '%40')
            db_url = f'mysql+pymysql://{self.username}:{self.password}@{self.host}{port}/{self.db_name}'
            print(f'db url is: {db_url}')
        else:
            raise ValueError(f"unsupported database type: {self.db_type}")

        self.engine = create_engine(
            db_url,
            pool_size=self.pool_size,
            pool_recycle=self.pool_recycle,
            echo=self.echo,
            isolation_level="AUTOCOMMIT"
        )

        self.Session = scoped_session(sessionmaker(
            bind=self.engine,
        ))

    @contextmanager
    def session_scope(self):
        session = self.Session()
        try:
            yield session
        except Exception as e:
            raise e
        finally:
            session.close()

    def dispose(self):
        if self.engine:
            self.engine.dispose()
            self.engine = None
            self.Session = None

db_manager = DatabaseManager(
    db_type=get_config('DB_TYPE'),
    host=get_config('DB_HOST', None),
    port=get_config('DB_PORT', None),
    username=get_config('DB_USER', None),
    password=get_config('DB_PWD', None),
    db_name=get_config('DB_NAME', 'mboss_dw'),)
