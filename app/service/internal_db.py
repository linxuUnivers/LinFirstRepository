import sqlalchemy
from sqlalchemy import text

from clients.database import db_manager
from exceptions.db_error import DatabaseError


class InternalDBOperator:
    def __init__(self):
        self.sql_query = ['select', 'show']

    def operate(self, sql: str) -> str:
        try:
            verb: str = sql.split(' ')[0].lower()
            if verb in self.sql_query:
                raise DatabaseError(message=f'your verb {verb} is not a operate verb')
            with db_manager.session_scope() as session:
                docs: sqlalchemy.engine.cursor.CursorResult = session.execute(
                    text(sql))
                return str(docs.rowcount)
        except Exception as e:
            raise DatabaseError(message=e)

    def query(self, sql: str) -> str:
        try:
            verb: str = sql.split(' ')[0].lower()
            if verb not in self.sql_query:
                raise DatabaseError(message=f'your verb {verb} is not a query verb')
            with db_manager.session_scope() as session:
                docs: sqlalchemy.engine.cursor.CursorResult = session.execute(
                    text(sql))
                return str(docs.all())
        except Exception as e:
            raise DatabaseError(message=e.__str__())