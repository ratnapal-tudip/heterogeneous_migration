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

with open('/home/ratnapal/heterogeneous_migration/dff_data_100.json', 'r') as f:
    data = json.load(f)

# First pass: collect all snake_case keys
all_keys = set()
for row in data:
    for key in row.keys():
        if key == 'WorkOrderId':
            all_keys.add('oracle_work_order_id')
        elif key == '_original_work_order_id':
            all_keys.add('original_work_order_id')
        elif key.startswith('__FLEX'):
            snake_key = key.lower().replace('__', '')
            if snake_key == 'flex__context': snake_key = 'flex_context'
            if snake_key == 'flex__context__display_value': snake_key = 'flex_context_display_value'
            all_keys.add(snake_key)
        else:
            snake_key = to_snake_case(key)
            if snake_key == 'sepc_r_i_t': snake_key = 'sepc_rit'
            all_keys.add(snake_key)

# Get existing columns
cursor.execute("DESCRIBE work_orders")
columns_info = cursor.fetchall()
valid_columns = {col[0] for col in columns_info}

# Alter table to add missing columns
missing_columns = all_keys - valid_columns
for col in missing_columns:
    print(f"Adding column: {col}")
    cursor.execute(f"ALTER TABLE work_orders ADD COLUMN {col} VARCHAR(255)")
conn.commit()

# Refresh valid columns
cursor.execute("DESCRIBE work_orders")
valid_columns = {col[0] for col in cursor.fetchall()}

# Second pass: update the rows
for row in data:
    snake_row = {}
    for key, value in row.items():
        if key == 'WorkOrderId':
            snake_key = 'oracle_work_order_id'
        elif key == '_original_work_order_id':
            snake_key = 'original_work_order_id'
        elif key.startswith('__FLEX'):
            snake_key = key.lower().replace('__', '')
            if snake_key == 'flex__context': snake_key = 'flex_context'
            if snake_key == 'flex__context__display_value': snake_key = 'flex_context_display_value'
        else:
            snake_key = to_snake_case(key)
            if snake_key == 'sepc_r_i_t': snake_key = 'sepc_rit'
        
        snake_row[snake_key] = value

    filtered_row = {k: v for k, v in snake_row.items() if k in valid_columns}
    
    if 'oracle_work_order_id' in filtered_row:
        oracle_work_order_id = filtered_row.pop('oracle_work_order_id')
        
        # We will do an UPDATE based on oracle_work_order_id
        if filtered_row:
            set_clause = ', '.join([f"{k} = %s" for k in filtered_row.keys()])
            values = list(filtered_row.values())
            values.append(oracle_work_order_id)
            
            sql = f"UPDATE work_orders SET {set_clause} WHERE oracle_work_order_id = %s"
            cursor.execute(sql, values)

conn.commit()
cursor.close()
conn.close()
print("Migration completed.")
