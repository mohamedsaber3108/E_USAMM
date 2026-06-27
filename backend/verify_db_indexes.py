"""Script to verify database indexes exist."""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.db import connection

def verify_indexes():
    with connection.cursor() as cursor:
        # For SQLite
        if connection.vendor == 'sqlite':
            cursor.execute("""
                SELECT name, tbl_name 
                FROM sqlite_master 
                WHERE type='index' 
                AND name LIKE '%badge%'
                ORDER BY tbl_name, name
            """)
            print("=== Badge Indexes ===")
            for row in cursor.fetchall():
                print(f"  {row[1]}: {row[0]}")
            
            cursor.execute("""
                SELECT name, tbl_name 
                FROM sqlite_master 
                WHERE type='index' 
                AND tbl_name LIKE 'courses_%'
                ORDER BY tbl_name, name
            """)
            print("\n=== Course Indexes ===")
            for row in cursor.fetchall():
                print(f"  {row[1]}: {row[0]}")
            
            cursor.execute("""
                SELECT name, tbl_name 
                FROM sqlite_master 
                WHERE type='index' 
                AND tbl_name = 'users_user'
                ORDER BY name
            """)
            print("\n=== User Indexes ===")
            for row in cursor.fetchall():
                print(f"  {row[1]}: {row[0]}")
        
        # For PostgreSQL
        elif connection.vendor == 'postgresql':
            cursor.execute("""
                SELECT indexname, tablename 
                FROM pg_indexes 
                WHERE tablename LIKE 'gamification_%'
                OR tablename LIKE 'courses_%'
                OR tablename = 'users_user'
                ORDER BY tablename, indexname
            """)
            print("=== Database Indexes ===")
            current_table = None
            for row in cursor.fetchall():
                if current_table != row[1]:
                    current_table = row[1]
                    print(f"\n{current_table}:")
                print(f"  {row[0]}")

if __name__ == '__main__':
    verify_indexes()