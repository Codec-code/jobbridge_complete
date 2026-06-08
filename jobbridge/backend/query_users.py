import pymysql

conn = pymysql.connect(
    host='localhost',
    user='root',
    password='nb4r@88',
    database='jobbridge'
)

cursor = conn.cursor()
cursor.execute('SELECT id, email, role, is_active, created_at FROM users ORDER BY id DESC LIMIT 5')

for row in cursor.fetchall():
    print(f'ID: {row[0]}, Email: {row[1]}, Role: {row[2]}, Active: {row[3]}, Created: {row[4]}')

cursor.close()
conn.close()