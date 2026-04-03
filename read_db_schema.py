import sqlite3

def read_database_schema(db_path='career_pathfinder.db'):
    """Read and display the schema of the database"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print("Database Schema:")
        print("=" * 50)
        
        for table in tables:
            table_name = table[0]
            print(f"\nTable: {table_name}")
            print("-" * 30)
            
            # Get table info
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns = cursor.fetchall()
            
            print("Columns:")
            for col in columns:
                cid, name, data_type, not_null, default_val, primary_key = col
                print(f"  {name} ({data_type}) {'NOT NULL' if not_null else ''} {'PRIMARY KEY' if primary_key else ''}")
        
        conn.close()
        return True
    except Exception as e:
        print(f"Error reading database schema: {e}")
        return False

def get_table_data(table_name, db_path='career_pathfinder.db', limit=10):
    """Get sample data from a specific table"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute(f"SELECT * FROM {table_name} LIMIT {limit};")
        rows = cursor.fetchall()
        
        # Get column names
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = [col[1] for col in cursor.fetchall()]
        
        print(f"\nSample Data from {table_name} (limit {limit}):")
        print("-" * 50)
        print(" | ".join(columns))
        print("-" * 50)
        
        for row in rows:
            print(" | ".join(str(val) for val in row))
        
        conn.close()
        return rows
    except Exception as e:
        print(f"Error reading table data: {e}")
        return None

if __name__ == "__main__":
    read_database_schema()
    
    # Optionally display some sample data
    print("\n" + "="*50)
    print("Sample Data from Tables:")
    print("="*50)
    
    tables_to_sample = ['users', 'jobs', 'applications', 'skills', 'interests']
    for table in tables_to_sample:
        try:
            get_table_data(table)
        except:
            print(f"Could not read data from {table}")