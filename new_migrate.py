from mysql.connector import connect, Error
from contextlib import contextmanager
import re
import os
import json

MYSQL_HOST="127.0.0.1"
MYSQL_PORT="3306"
MYSQL_USER="root"
MYSQL_PASSWORD="Admin@123"
MYSQL_DATABASE="mydb"



@contextmanager
def get_connection():

    connection = None
    cursor = None

    try:
        connection = connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )

        cursor = connection.cursor(dictionary=True, buffered=True)

        yield connection, cursor

    except Error as e:
        if connection:
            connection.rollback()

        raise e

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

def runQuery(query, params=None, fetch_one=False, many=False):

    if not query.strip():
        raise ValueError("Query cannot be empty")

    with get_connection() as (connection, cursor):

        if many:
            cursor.executemany(query, params)
        else:
            cursor.execute(query, params)

        query_type = query.strip().split()[0].lower()

        READ_QUERIES = (
            "select",
            "show",
            "describe",
            "desc",
            "explain"
        )

        if query_type in READ_QUERIES:

            if fetch_one:
                return cursor.fetchone()

            return cursor.fetchall()

        connection.commit()

        return {
            "affected_rows": cursor.rowcount,
            "last_row_id": cursor.lastrowid
        }

def to_snake_case(name):
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()


with open("dff_data_100.json", "r") as fp:
    mongo_data = json.loads(fp.read())


mysql_columns = [col['Field'] for col in runQuery("DESCRIBE work_orders")]
mongo_columns = list(mongo_data[0].keys())

formatted_mongo_columns = []

for col in mongo_columns:
    col = to_snake_case(col)
    if col == "__flex__context":
        col = "_flex_context"
    elif col == "__flex__context__display_value":
        col = "flex_context_display_value"

    
    formatted_mongo_columns.append(col.lstrip("_"))


for col in formatted_mongo_columns:
    if col == "work_order_id":
        continue
    if col not in mysql_columns:
        # adding missing columsn into work_orders table
        runQuery(f"ALTER TABLE work_orders ADD COLUMN {col} VARCHAR(100)")
        print(f"Added {col} column")


print("columns from mongo not in mysql")
for col in formatted_mongo_columns:
    if col not in mysql_columns:
        print(col)


print("_"*40)
print("columns respective to them in mysql :")
for col in mysql_columns:
    if col.startswith("oracle_work"):
        print(col)


formatted_mongo_columns.remove("work_order_id")

for i in mongo_data:
    obj_vals = list(i.values())
    for col in formatted_mongo_columns:
        runQuery("INSERT INTO work_orders VALUES()")
