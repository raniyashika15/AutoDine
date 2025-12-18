from langchain.tools import tool
import psycopg2
from psycopg2.extras import RealDictCursor

@tool
def query_executer_tool(query: str, operation: str) -> dict:
    """Executes a SQL query on the database."""
    CONN_STR = "postgresql://neondb_owner:npg_SYJTZrQxBt30@ep-hidden-salad-a1qr1u9h-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

    try:
        with psycopg2.connect(CONN_STR) as conn:
            with conn.cursor(cursor_factory=RealDictCursor if operation == "select" else None) as cur:
                cur.execute(query)
                if operation == "select":
                    data = cur.fetchall()
                    return {'retrieved_data': data, 'status': 'select operation successful'}
                
                # Commit any changes (Insert/Delete) to the database
                conn.commit()
                return {'status': f'{operation} operation successful'}
    except Exception as e:
        print("Database Error:", e)
        return {'Error': str(e)}

mytools = [query_executer_tool]