from sqlalchemy import text, CursorResult

from database import db_manager

with db_manager.session_scope() as session:
    # 在这里使用 session 进行数据库操作，比如查询、插入、更新等
    result: CursorResult = session.execute(text(f"SELECT urlname FROM chat_prc_docs_info where docnum='TD-0000996' and useful=1"))
    # l = result.all().__len__()
    for row in result:
        print(row[0])
