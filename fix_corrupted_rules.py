import sys
sys.path.insert(0, r'c:\Users\mehya\test anty')

import sqlite3
import re

# Connect to database
conn = sqlite3.connect('gift_monitor.db')
cursor = conn.cursor()

# Get all rules
cursor.execute("SELECT rule_id, model, backdrop FROM rules")
rules = cursor.fetchall()

print(f"Found {len(rules)} rules to check\n")

updated_count = 0

for rule_id, model, backdrop in rules:
    # Fix model: extract only the first line after removing "Model:"
    new_model = model
    new_backdrop = backdrop
    
    if model and '\n' in model:
        # Model contains newlines - extract first line only
        first_line = model.split('\n')[0].strip()
        # Remove percentage if present
        if '%' in first_line:
            first_line = first_line.split('%')[0].strip()
            # Remove number before %
            parts = first_line.rsplit(' ', 1)
            if len(parts) > 1 and parts[1].replace('.', '').isdigit():
                first_line = parts[0].strip()
        new_model = first_line
        
    if backdrop and '\n' in backdrop:
        # Backdrop contains newlines - extract first line only
        first_line = backdrop.split('\n')[0].strip()
        # Remove percentage if present
        if '%' in first_line:
            first_line = first_line.split('%')[0].strip()
            # Remove number before %
            parts = first_line.rsplit(' ', 1)
            if len(parts) > 1 and parts[1].replace('.', '').isdigit():
                first_line = parts[0].strip()
        new_backdrop = first_line
    
    # Update if changed
    if new_model != model or new_backdrop != backdrop:
        print(f"Rule ID {rule_id}:")
        if new_model != model:
            print(f"  Model: '{model[:50]}...' -> '{new_model}'")
        if new_backdrop != backdrop:
            print(f"  Backdrop: '{backdrop[:50]}...' -> '{new_backdrop}'")
        print()
        
        cursor.execute(
            "UPDATE rules SET model = ?, backdrop = ? WHERE rule_id = ?",
            (new_model, new_backdrop, rule_id)
        )
        updated_count += 1

conn.commit()
conn.close()

print(f"\n✅ Fixed {updated_count} corrupted rules!")
