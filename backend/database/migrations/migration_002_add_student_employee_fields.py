"""
Migration script to add Student and Employee fields to the persons table.
"""
from sqlalchemy import text
from backend.database.session import engine


def migrate():
    """Add columns for student and employee record requirements."""
    columns_to_add = [
        # Student fields
        ("admission_number", "VARCHAR(50)"),
        ("gender", "VARCHAR(20)"),
        ("grade", "VARCHAR(50)"),
        ("class_name", "VARCHAR(50)"),
        ("section", "VARCHAR(50)"),
        ("academic_session", "VARCHAR(50)"),
        ("status", "VARCHAR(50)"),
        ("assigned_entrance_policy", "VARCHAR(100)"),
        
        # Employee fields
        ("employee_id", "VARCHAR(50)"),
        ("designation", "VARCHAR(100)"),
        ("shift", "VARCHAR(50)"),
        ("grace_period", "INTEGER"),
        ("joining_date", "TIMESTAMP"),
    ]
    
    with engine.connect() as conn:
        print("Starting schema migration...")
        
        # Check existing columns in 'persons' table
        result = conn.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'persons';"
        ))
        existing_cols = {row[0] for row in result.fetchall()}
        
        for col_name, col_type in columns_to_add:
            if col_name not in existing_cols:
                print(f"Adding column '{col_name}' ({col_type})...")
                try:
                    conn.execute(text(f"ALTER TABLE persons ADD COLUMN {col_name} {col_type};"))
                    conn.commit()
                    print(f"[OK] Column '{col_name}' added successfully")
                except Exception as e:
                    print(f"[FAIL] Failed to add column '{col_name}': {e}")
            else:
                print(f"Column '{col_name}' already exists.")
                
        print("Schema migration complete.")


if __name__ == "__main__":
    migrate()
