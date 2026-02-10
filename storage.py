import aiosqlite
import logging
from config import DB_FILE

logger = logging.getLogger(__name__)

async def get_connection():
    return await aiosqlite.connect(DB_FILE)

async def init_db():
    async with aiosqlite.connect(DB_FILE) as conn:
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS rules (
                rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_chat_id INTEGER,
                gift_name TEXT NOT NULL,
                model TEXT,
                backdrop TEXT,
                match_mode TEXT, -- 'A', 'B', 'C'
                max_price_ton REAL,
                source_scope TEXT DEFAULT 'ALL',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                original_link TEXT
            )
        ''')
        
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS seen_listings (
                listing_uid TEXT PRIMARY KEY,
                source TEXT,
                first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen_at TIMESTAMP
            )
        ''')
        
        await conn.commit()
    logger.info("Database initialized.")

async def add_rule(user_chat_id, gift_name, model, backdrop, match_mode, max_price_ton, original_link):
    async with aiosqlite.connect(DB_FILE) as conn:
        cursor = await conn.execute('''
            INSERT INTO rules (user_chat_id, gift_name, model, backdrop, match_mode, max_price_ton, original_link)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_chat_id, gift_name, model, backdrop, match_mode, max_price_ton, original_link))
        await conn.commit()
        return cursor.lastrowid

async def get_rules(user_chat_id=None):
    async with aiosqlite.connect(DB_FILE) as conn:
        conn.row_factory = aiosqlite.Row
        if user_chat_id:
            cursor = await conn.execute('SELECT * FROM rules WHERE user_chat_id = ?', (user_chat_id,))
        else:
            cursor = await conn.execute('SELECT * FROM rules')
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

async def delete_rule(rule_id, user_chat_id):
    async with aiosqlite.connect(DB_FILE) as conn:
        cursor = await conn.execute('DELETE FROM rules WHERE rule_id = ? AND user_chat_id = ?', (rule_id, user_chat_id))
        await conn.commit()
        return cursor.rowcount > 0

def delete_all_rules(user_chat_id):
    """Delete all rules for a specific user. Returns count of deleted rules."""
    import sqlite3
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM rules WHERE user_chat_id = ?', (user_chat_id,))
    conn.commit()
    count = cursor.rowcount
    conn.close()
    return count

async def is_listing_seen(listing_uid):
    async with aiosqlite.connect(DB_FILE) as conn:
        cursor = await conn.execute('SELECT 1 FROM seen_listings WHERE listing_uid = ?', (listing_uid,))
        result = await cursor.fetchone()
        return result is not None

async def migrate_corrupted_rules():
    """
    One-time migration to fix corrupted rules where model/backdrop contain multi-line text.
    Detects rules with newlines or 'Backdrop:'/'Symbol:' in model field and cleans them.
    Returns list of migrated rule IDs.
    """
    async with aiosqlite.connect(DB_FILE) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute('SELECT * FROM rules')
        rules = await cursor.fetchall()
        
        migrated_ids = []
        
        for rule in rules:
            rule_id = rule['rule_id']
            model = rule['model'] or ""
            backdrop = rule['backdrop'] or ""
            
            # Check if migration needed
            needs_migration = False
            if '\n' in model or 'Backdrop:' in model or 'Symbol:' in model or 'Gifted' in model:
                needs_migration = True
            
            if not needs_migration:
                continue
            
            # Parse multi-line model field
            lines = model.split('\n')
            
            new_model = ""
            new_backdrop = backdrop  # Keep existing if already set
            
            for line in lines:
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    continue
                
                # Stop at "Gifted by" or similar
                if 'Gifted' in line or 'Owner' in line or 'Quantity' in line:
                    break
                
                # Extract backdrop if present and not already set
                if line.startswith('Backdrop:'):
                    if not new_backdrop:  # Only if backdrop is empty
                        new_backdrop = line.split('Backdrop:', 1)[1].strip()
                        # Remove percentage if present
                        if '%' in new_backdrop:
                            new_backdrop = new_backdrop.split('%')[0].strip()
                            parts = new_backdrop.rsplit(' ', 1)
                            if len(parts) > 1 and parts[1].replace('.', '').isdigit():
                                new_backdrop = parts[0].strip()
                    continue
                
                # Skip Symbol line
                if line.startswith('Symbol:'):
                    continue
                
                # First non-label line is the model
                if not new_model:
                    new_model = line
                    # Remove percentage if present
                    if '%' in new_model:
                        new_model = new_model.split('%')[0].strip()
                        parts = new_model.rsplit(' ', 1)
                        if len(parts) > 1 and parts[1].replace('.', '').isdigit():
                            new_model = parts[0].strip()
            
            # Update the rule
            await conn.execute(
                'UPDATE rules SET model = ?, backdrop = ? WHERE rule_id = ?',
                (new_model, new_backdrop, rule_id)
            )
            migrated_ids.append(rule_id)
            logger.info(f"Migrated rule {rule_id}: model='{model[:50]}...' → '{new_model}', backdrop → '{new_backdrop}'")
        
        await conn.commit()
        
        if migrated_ids:
            logger.info(f"✅ Migrated {len(migrated_ids)} broken rules: {migrated_ids}")
        else:
            logger.info("No corrupted rules found - all clean!")
        
        return migrated_ids

async def mark_listing_seen(listing_uid, source):
    async with aiosqlite.connect(DB_FILE) as conn:
        # Check first to decide between INSERT or UPDATE
        if await is_listing_seen(listing_uid):
            await conn.execute('UPDATE seen_listings SET last_seen_at = CURRENT_TIMESTAMP WHERE listing_uid = ?', (listing_uid,))
        else:
            await conn.execute('INSERT INTO seen_listings (listing_uid, source, last_seen_at) VALUES (?, ?, CURRENT_TIMESTAMP)', (listing_uid, source))
        await conn.commit()

# Initialize DB on module load (or call explicitly)
# Note: In async, we can't await at module level. We should call init_db() in main.py
