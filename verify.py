import json
import pymysql
import re

def to_snake_case(name):
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

# Database connection
conn = pymysql.connect(
    host='127.0.0.1',
    user='root',
    password='Admin@123',
    database='mydb'
)
cursor = conn.cursor()

with open('dff_data_100.json', 'r') as f:
    data = json.load(f)[0]
    mongo_columns = [to_snake_case(col) for col in data.keys()]


# Get existing columns
cursor.execute("DESCRIBE work_orders")
columns_info = cursor.fetchall()
mysql_columns = [col[0] for col in columns_info]

# print(len(valid_columns))
# for col in valid_columns:
#     print(col)

print("Mongodb columns not present in mysql :")
print("-"*40)

for col in mongo_columns:
    if col.lstrip("_") not in mysql_columns:
        print(col)

print("-"*40)


print("mysql columns respective to them:")
print("-"*40)

for col in mysql_columns:
    if col.startswith('flex') or col.startswith("oracle_work"):
        print(col)



cursor.execute("SELECT * FROM work_orders where oracle_work_order_id=1142")
dataset = cursor.fetchall()
column_names = [desc[0] for desc in cursor.description]

print("_"*40)
print("Data for MongoDB columns from MySQL:")
print("_"*40)

for row in dataset:
    row_data = dict(zip(column_names, row))
    for mongo_col in mongo_columns:
        mysql_col = mongo_col.lstrip('_')
        if mysql_col in row_data:
            print(f"{mysql_col}: {row_data[mysql_col]}")
    print("_"*40)
