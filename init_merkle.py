import hashlib
from datetime import datetime
import sqlite3
import os

def get_db_connection():
    conn = sqlite3.connect('voting_system.db')
    conn.row_factory = sqlite3.Row
    return conn

def build_merkle_tree(data):
    if not data:
        return None, [], []
    
    # Store all levels of the tree
    all_levels = []
    
    # Calculate initial leaves
    leaves = [hashlib.sha256(str(d).encode()).hexdigest() for d in data]
    all_levels.append(leaves)  # Add leaf level to all_levels
    
    # Build tree bottom-up
    current_level = leaves
    while len(current_level) > 1:
        new_level = []
        for i in range(0, len(current_level), 2):
            left = current_level[i]
            right = current_level[i+1] if i+1 < len(current_level) else left
            combined = left + right
            new_level.append(hashlib.sha256(combined.encode()).hexdigest())
        all_levels.append(new_level)  # Add each new level to all_levels
        current_level = new_level
    
    # Root is the last hash in the last level
    root = current_level[0] if current_level else None
    
    # Create relationships for visualization
    relationships = []
    for level_idx in range(len(all_levels) - 1):
        current_level = all_levels[level_idx]
        parent_level = all_levels[level_idx + 1]
        for i in range(0, len(current_level), 2):
            parent_idx = i // 2
            if parent_idx < len(parent_level):
                relationships.append({
                    'parent': parent_level[parent_idx],
                    'children': [
                        current_level[i],
                        current_level[i + 1] if i + 1 < len(current_level) else current_level[i]
                    ]
                })
    
    return root, all_levels, relationships

def save_merkle_tree_to_file(voter_ids, merkle_root, all_levels):
    # Create static directory if it doesn't exist
    if not os.path.exists('static'):
        os.makedirs('static')
        
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'merkle_tree_{timestamp}.txt'
    
    with open(f'static/{filename}', 'w') as f:
        f.write("Merkle Tree Structure\n")
        f.write("===================\n\n")
        f.write(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Number of voters: {len(voter_ids)}\n\n")
        
        f.write("Voter IDs:\n")
        f.write("----------\n")
        for voter_id in voter_ids:
            f.write(f"{voter_id}\n")
        f.write("\n")
        
        f.write("Tree Levels (bottom-up):\n")
        f.write("------------------------\n")
        for i, level in enumerate(all_levels):
            f.write(f"\nLevel {len(all_levels) - i - 1}:\n")
            for hash_value in level:
                f.write(f"{hash_value}\n")
        
        f.write("\nRoot Hash:\n")
        f.write("---------\n")
        f.write(merkle_root)
    
    return filename

def generate_merkle_tree():
    try:
        # Get voter IDs from database
        conn = get_db_connection()
        voters = conn.execute('SELECT voter_id FROM users').fetchall()
        voter_ids = [voter['voter_id'] for voter in voters]
        conn.close()

        # Generate the Merkle tree
        merkle_root, all_levels, relationships = build_merkle_tree(voter_ids)
        
        # Save to file
        if merkle_root:
            filename = save_merkle_tree_to_file(voter_ids, merkle_root, all_levels)
            return {
                'success': True,
                'merkleRoot': merkle_root,
                'levels': all_levels,
                'relationships': relationships,
                'filename': filename
            }
        else:
            return {
                'success': False,
                'error': 'Could not generate Merkle Tree'
            }

    except Exception as e:
        print(f"Error generating Merkle Tree: {e}")
        return {
            'success': False,
            'error': f'Error generating Merkle Tree: {str(e)}'
        }

if __name__ == '__main__':
    result = generate_merkle_tree()
    if result['success']:
        print(f"Merkle tree generated successfully!")
        print(f"Root hash: {result['merkleRoot']}")
        print(f"File saved as: {result['filename']}")
    else:
        print(f"Error: {result['error']}")