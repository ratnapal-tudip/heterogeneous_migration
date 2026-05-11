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


# Creating the mapping and inserting the data
column_mapping = {}

for original_key, formatted_col in zip(mongo_columns, formatted_mongo_columns):
    if formatted_col == "work_order_id":
        column_mapping["oracle_work_order_id"] = original_key
    else:
        column_mapping[formatted_col] = original_key

insert_columns = list(column_mapping.keys())
print(insert_columns)

# We only want to update the columns that are present in MongoDB
update_columns = [col for col in insert_columns if col != "oracle_work_order_id"]

set_clause = ", ".join([f"{col} = %s" for col in update_columns])

update_query = f"""
    UPDATE work_orders 
    SET {set_clause}
    WHERE oracle_work_order_id = %s
"""

values_list = []
for i in mongo_data:
    row_values = []
    
    # Values for the SET clause
    for mysql_col in update_columns:
        mongo_key = column_mapping[mysql_col]
        val = i.get(mongo_key)
        
        if isinstance(val, (dict, list)):
            val = json.dumps(val)
            
        row_values.append(val)
        
    # Value for the WHERE clause (oracle_work_order_id)
    mongo_key = column_mapping["oracle_work_order_id"]
    val = i.get(mongo_key)
    row_values.append(val)
        
    values_list.append(tuple(row_values))

runQuery(update_query, values_list, many=True)
print(f"Updated {len(values_list)} rows successfully")
