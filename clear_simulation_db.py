import sqlite3
import os

def clear_simulations_table():
    """
    Connects to the simulations.db SQLite database and deletes all entries
    from the 'simulations' table.
    """
    db_path = 'simulations.db'
    
    # Check if the database file exists
    if not os.path.exists(db_path):
        print(f"Error: Database file '{db_path}' not found in the current directory ({os.getcwd()}).")
        return

    conn = None  # Initialize conn to None
    try:
        # Connect to the SQLite database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # SQL command to delete all entries from the simulations table
        sql_command = "DELETE FROM simulations;"
        
        # Execute the SQL command
        cursor.execute(sql_command)
        
        # Commit the transaction
        conn.commit()
        
        print(f"Successfully cleared all entries from the 'simulations' table in '{db_path}'.")
        print(f"{cursor.rowcount} rows deleted.")

    except sqlite3.Error as e:
        print(f"An SQLite error occurred: {e}")
        if conn:
            conn.rollback() # Rollback in case of error
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        if conn:
            conn.rollback() # Rollback in case of error
    finally:
        # Close the database connection
        if conn:
            conn.close()

if __name__ == '__main__':
    clear_simulations_table()