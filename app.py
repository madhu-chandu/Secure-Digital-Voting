import os
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import hashlib
import pickle
import random
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.urandom(24)
def build_merkle_tree(data):
    if not data:
        return None
    leaves = [hashlib.sha256(str(d).encode()).hexdigest() for d in data]
    tree = leaves
    while len(tree) > 1:
        new_level = []
        for i in range(0, len(tree), 2):
            left = tree[i]
            right = tree[i+1] if i+1 < len(tree) else left
            combined = left + right
            new_level.append(hashlib.sha256(combined.encode()).hexdigest())
        tree = new_level
    return tree[0] if tree else None
# Database connection
def get_db_connection():
    conn = sqlite3.connect('voting_system.db')
    conn.row_factory = sqlite3.Row
    return conn
def modify_database():
    try:
        # Connect to the database
        conn = sqlite3.connect('voting_system.db')
        cursor = conn.cursor()
        # Add the new columns
        cursor.execute('ALTER TABLE users ADD COLUMN otp TEXT')
        cursor.execute('ALTER TABLE users ADD COLUMN otp_expiry TIMESTAMP')
        # Commit the changes
        conn.commit()
        print("Database modified successfully!")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Columns already exist!")
        else:
            print(f"An error occurred: {e}")
    finally:
        conn.close()
# Run the modification
modify_database()
# Admin password (hashed)
ADMIN_PASSWORD_HASH = hashlib.sha256("admin123".encode()).hexdigest()
# Routes
@app.route('/')
def index():
    return render_template('index.html')
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        data = request.get_json()
        password = data.get('password')
        if hashlib.sha256(password.encode()).hexdigest() == ADMIN_PASSWORD_HASH:
            session['admin_logged_in'] = True
            return jsonify({'success': True})
        return jsonify({'success': False, 'message': 'Incorrect password'})
    return render_template('admin_login.html')
@app.route('/admin_menu')
def admin_menu():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('admin_menu.html')
@app.route('/voter_login', methods=['GET', 'POST'])
def voter_login():
    if request.method == 'GET':
        conn = get_db_connection()
        voting_status = conn.execute('SELECT status, stop_time FROM voting_status').fetchone()
        allow_access = False
        if voting_status:
            if voting_status['status'] == 'started':
                allow_access = True
            elif voting_status['status'] == 'stopped' and voting_status['stop_time']:
                stop_time = datetime.fromisoformat(voting_status['stop_time'])
                time_diff = datetime.now() - stop_time
                if time_diff.total_seconds() <= 86400:  # 24 hours in seconds
                    allow_access = True
        conn.close()
        if allow_access:
            return render_template('voter_login.html')
        else:
            return render_template('voter_login.html', voting_inactive=True)
    elif request.method == 'POST':
        try:
            data = request.get_json()
            if not data:
                return jsonify({'success': False, 'message': 'No data received'}), 400
            voter_id = data.get('voterId')
            if not voter_id:
                return jsonify({'success': False, 'message': 'Voter ID is required'}), 400
            conn = get_db_connection()
            # Check voting status and 24-hour window
            voting_status = conn.execute('SELECT status, stop_time FROM voting_status').fetchone()
            allow_access = False
            if voting_status:
                if voting_status['status'] == 'started':
                    allow_access = True
                elif voting_status['status'] == 'stopped' and voting_status['stop_time']:
                    stop_time = datetime.fromisoformat(voting_status['stop_time'])
                    time_diff = datetime.now() - stop_time
                    if time_diff.total_seconds() <= 86400:  # 24 hours in seconds
                        allow_access = True
            if not allow_access:
                conn.close()
                return jsonify({
                    'success': False,
                    'message': 'Access to the voting system has expired. The 24-hour window after voting ended has passed.'
                }), 403
            voter = conn.execute('SELECT * FROM users WHERE voter_id = ?', (voter_id,)).fetchone()
            conn.close()
            if voter:
                session['voter_id'] = voter_id
                return jsonify({
                    'success': True,
                    'message': 'Login successful'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'Invalid Voter ID'
                })
        except Exception as e:
            print(f"Error in voter login: {str(e)}")
            return jsonify({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            }), 500
def send_otp_email(email, otp):
    # Configure these with your email settings
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587
    SENDER_EMAIL = "fatimanb953@gmail.com"  # Replace with your email
    APP_PASSWORD = "vazb qnwb ltxr wnpj"     # Replace with your app password
    try:
        msg = EmailMessage()
        msg.set_content(f"Your OTP for voting verification is: {otp}\n\nThis OTP will expire in 5 minutes.")
        msg['Subject'] = 'Voting System OTP Verification'
        msg['From'] = SENDER_EMAIL
        msg['To'] = email
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False
@app.route('/send_otp', methods=['POST'])
def send_otp():
    data = request.get_json()
    voter_id = data.get('voter_id')
    if not voter_id:
        print("No voter ID provided")
        return jsonify({'success': False, 'message': 'Voter ID is required'}), 400
    conn = get_db_connection()
    try:
        # Get voter's email from database
        voter = conn.execute('SELECT email FROM users WHERE voter_id = ?', (voter_id,)).fetchone()
        if not voter:
            print(f"No voter found for ID: {voter_id}")
            return jsonify({'success': False, 'message': 'Invalid Voter ID'}), 404        
        print(f"Found voter email: {voter['email']}")  # Debug print
        # Generate OTP
        otp = ''.join([str(random.randint(0, 9)) for _ in range(4)])
        print(f"Generated OTP: {otp}")  # Debug print
        # Store OTP and its expiration time
        expiration_time = datetime.now() + timedelta(minutes=5)
        conn.execute('''
            UPDATE users 
            SET otp = ?, otp_expiry = ? 
            WHERE voter_id = ?
        ''', (otp, expiration_time, voter_id))
        conn.commit()
        # Send OTP via email
        email_success = send_otp_email(voter['email'], otp)
        if email_success:
            print("OTP email sent successfully")
            return jsonify({'success': True, 'message': 'OTP sent successfully'})
        else:
            print("Failed to send OTP email")
            return jsonify({'success': False, 'message': 'Failed to send OTP'}), 500
    except Exception as e:
        print(f"Detailed error in send_otp: {str(e)}")
        return jsonify({'success': False, 'message': f'An error occurred: {str(e)}'}), 500
    finally:
        conn.close()
@app.route('/verify_otp', methods=['POST'])
def verify_otp():
    data = request.get_json()
    voter_id = data.get('voter_id')
    submitted_otp = data.get('otp')
    if not voter_id or not submitted_otp:
        return jsonify({'success': False, 'message': 'Both Voter ID and OTP are required'}), 400
    conn = get_db_connection()
    try:
        # Check OTP and its expiration
        voter = conn.execute('''
            SELECT otp, otp_expiry 
            FROM users 
            WHERE voter_id = ?
        ''', (voter_id,)).fetchone()
        if not voter or not voter['otp']:
            return jsonify({'success': False, 'message': 'Invalid OTP'}), 400
        if datetime.now() > datetime.fromisoformat(voter['otp_expiry']):
            return jsonify({'success': False, 'message': 'OTP has expired'}), 400
        if submitted_otp != voter['otp']:
            return jsonify({'success': False, 'message': 'Invalid OTP'}), 400
        # Clear OTP after successful verification
        conn.execute('''
            UPDATE users 
            SET otp = NULL, otp_expiry = NULL 
            WHERE voter_id = ?
        ''', (voter_id,))
        conn.commit()
        # Set session
        session['voter_id'] = voter_id
        return jsonify({'success': True, 'message': 'OTP verified successfully'})
    except Exception as e:
        print(f"Error verifying OTP: {e}")
        return jsonify({'success': False, 'message': 'An error occurred'}), 500
    finally:
        conn.close()
@app.route('/voter_menu')
def voter_menu():
    if 'voter_id' not in session:
        return redirect(url_for('voter_login'))
    return render_template('voter_menu.html')
@app.route('/verify_vote_page')
def verify_vote_page():
    if 'voter_id' not in session:
        return redirect(url_for('voter_login'))
    return render_template('verify_vote.html')
@app.route('/verify_vote', methods=['POST'])
def verify_vote():
    data = request.get_json()
    hash_value = data.get('hashValue')
    token_number = data.get('tokenNumber')
    conn = get_db_connection()
    vote_record = conn.execute('''
        SELECT * FROM vote_records 
        WHERE hash_value = ? AND token_number = ?
    ''', (hash_value, token_number)).fetchone()
    conn.close()
    if vote_record:
        return jsonify({
            'success': True,
            'vote_time': vote_record['vote_time'],
            'candidate_name': vote_record['candidate_name']
        })
    return jsonify({
        'success': False,
        'message': 'No vote found with these credentials'
    })
@app.route('/add_voter_page')
def add_voter_page():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('add_voter.html')
@app.route('/add_voter', methods=['POST'])
def add_voter():
    if not session.get('admin_logged_in'):
        return jsonify({'message': 'Unauthorized'}), 403
    data = request.get_json()
    voter_id = data.get('voterId')
    name = data.get('name')
    email = data.get('email')
    location = data.get('location')  # Add this line
    if not voter_id or not name or not email or not location:  # Add location check
        return jsonify({'message': 'All fields are required'}), 400
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO users (voter_id, name, email, location, has_voted) VALUES (?, ?, ?, ?, 0)', 
                     (voter_id, name, email, location))  # Add location here
        conn.commit()
        return jsonify({'message': 'Voter added successfully'})
    except sqlite3.IntegrityError:
        return jsonify({'message': 'Voter ID already exists'}), 400
    finally:
        conn.close()
@app.route('/add_candidate_page')
def add_candidate_page():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('add_candidate.html')
@app.route('/add_candidate', methods=['POST'])
def add_candidate():
    if not session.get('admin_logged_in'):
        return jsonify({'message': 'Unauthorized'}), 403
    data = request.get_json()
    candidate_name = data.get('candidateName')
    location = data.get('location')  # Add this line
    if not candidate_name or not location:  # Add location check
        return jsonify({'message': 'Candidate name and location are required'}), 400
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO candidates (name, location, votes) VALUES (?, ?, 0)', 
                     (candidate_name, location))  # Add location here
        conn.commit()
        return jsonify({'message': 'Candidate added successfully'})
    except sqlite3.IntegrityError:
        return jsonify({'message': 'Candidate already exists'}), 400
    finally:
        conn.close()
@app.route('/get_candidates')
def get_candidates():
    if 'voter_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 403
    voter_id = session['voter_id']
    conn = get_db_connection()
    try:
        # Get voter's location
        voter = conn.execute('SELECT location FROM users WHERE voter_id = ?', (voter_id,)).fetchone()
        if not voter or not voter['location']:
            return jsonify({'error': 'Voter location not found'}), 404
        voter_location = voter['location']
        # Fetch candidates only from the voter's location
        candidates = conn.execute('''
            SELECT name 
            FROM candidates 
            WHERE location = ?
        ''', (voter_location,)).fetchall()
        if not candidates:
            return jsonify({
                'candidates': [], 
                'message': 'No candidates found for your location'
            })
        candidate_names = [row['name'] for row in candidates]
        return jsonify({
            'candidates': candidate_names,
            'location': voter_location
        })
    except Exception as e:
        print(f"Error fetching candidates: {e}")
        return jsonify({'error': 'Error fetching candidates'}), 500
    finally:
        conn.close()
@app.route('/start_voting_page')
def start_voting_page():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('start_voting.html')
@app.route('/start_voting', methods=['POST'])
def start_voting():
    if not session.get('admin_logged_in'):
        return jsonify({'message': 'Unauthorized'}), 403
    conn = get_db_connection()
    conn.execute("UPDATE voting_status SET status = 'started'")
    conn.commit()
    conn.close()
    return jsonify({'message': 'Voting started successfully'})
@app.route('/stop_voting_page')
def stop_voting_page():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('stop_voting.html')
@app.route('/stop_voting', methods=['POST'])
def stop_voting():
    if not session.get('admin_logged_in'):
        return jsonify({'message': 'Unauthorized'}), 403
    conn = get_db_connection()
    current_time = datetime.now().isoformat()
    conn.execute("UPDATE voting_status SET status = 'stopped', stop_time = ?", (current_time,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Voting stopped successfully'})
@app.route('/cast_vote_page')  # New route to serve the HTML page
def cast_vote_page():
    if 'voter_id' not in session:  # Protect the route
        return redirect(url_for('voter_login')) # Redirect to voter login if not logged in
    return render_template('cast_vote.html') # Render the cast_vote.html template
@app.route('/cast_vote', methods=['POST'])
def cast_vote():
    voter_id = session.get('voter_id')
    if not voter_id:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    conn = get_db_connection()
    try:
        # Check the current voting status
        voting_status = conn.execute('SELECT status FROM voting_status').fetchone()
        if not voting_status or voting_status['status'] != 'started':
            return jsonify({
                'success': False, 
                'message': 'Voting is not currently active. Please wait for the admin to start the voting process.'
            }), 400
        # Check if voter has already voted
        existing_vote = conn.execute('SELECT 1 FROM vote_records WHERE voter_id = ?', 
                                     (voter_id,)).fetchone()
        if existing_vote:
            return jsonify({
                'success': False, 
                'message': 'You have already voted. Multiple voting is not allowed.'
            }), 400
        # Get voter's location
        voter_location = conn.execute('SELECT location FROM users WHERE voter_id = ?', 
                                    (voter_id,)).fetchone()['location']
        data = request.get_json()
        candidate = data.get('candidate')
        # Verify candidate location matches voter location
        candidate_info = conn.execute('SELECT location FROM candidates WHERE name = ?', 
                                        (candidate,)).fetchone()
        if not candidate_info:
            return jsonify({
                'success': False, 
                'message': 'Invalid candidate selected'
            }), 400
        if candidate_info['location'] != voter_location:
            return jsonify({
                'success': False, 
                'message': 'You can only vote for candidates in your location'
            }), 400
        # Generate hash and token
        vote_time = datetime.now().isoformat()
        vote_data = f"{voter_id}-{candidate}-{vote_time}"
        hash_value = hashlib.sha256(vote_data.encode()).hexdigest()
        # Get next token number
        last_token = conn.execute('SELECT MAX(token_number) as last_token FROM vote_records').fetchone()
        token_number = (last_token['last_token'] or 0) + 1
        # Record the vote
        conn.execute('''
            INSERT INTO vote_records (voter_id, candidate_name, vote_time, hash_value, token_number)
            VALUES (?, ?, ?, ?, ?)
        ''', (voter_id, candidate, vote_time, hash_value, token_number))
        # Update vote counts
        conn.execute('UPDATE candidates SET votes = votes + 1 WHERE name = ?', (candidate,))
        conn.execute('UPDATE users SET has_voted = 1 WHERE voter_id = ?', (voter_id,))
        conn.commit()
        return jsonify({
            'success': True,
            'message': 'Vote cast successfully',
            'hash_value': hash_value,
            'token_number': token_number
        })
    except Exception as e:
        print(f"Error casting vote: {e}")
        conn.rollback()
        return jsonify({
            'success': False, 
            'message': 'An error occurred while processing your vote.'
        }), 500
    finally:
        conn.close()
@app.route('/admin_view_results')
def admin_view_results():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    conn = get_db_connection()
    try:
        # Fetch the current voting status
        voting_status = conn.execute('SELECT status FROM voting_status').fetchone()['status']
        # Fetch results (always available)
        results = conn.execute('SELECT name, votes, location FROM candidates').fetchall()
        results_list = [dict(row) for row in results]
        # Fetch the winner only if voting is stopped
        winner = None
        if voting_status == 'stopped':
            winner = conn.execute('''
                SELECT name, votes, location 
                FROM candidates 
                ORDER BY votes DESC 
                LIMIT 1
            ''').fetchone()
        # Pass is_admin=True to indicate the user is an admin
        return render_template('view_results.html', results=results_list, winner=winner, voting_status=voting_status, is_admin=True)
    except Exception as e:
        print(f"Error in admin_view_results: {e}")
        return jsonify({'error': 'Error fetching results'}), 500
    finally:
        conn.close()
@app.route('/get_results')
def get_results():
    conn = get_db_connection()
    try:
        # Get both name, votes AND location for each candidate
        results = conn.execute('SELECT name, votes, location FROM candidates').fetchall()
        results_list = [dict(row) for row in results]
        return jsonify({'results': results_list})
    except Exception as e:
        print(f"Error fetching results: {e}")
        return jsonify({'error': 'Error fetching results'}), 500
    finally:
        conn.close()
@app.route('/announce_winner_page')
def announce_winner_page():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('announce_winner.html')

@app.route('/announce_winner')
def announce_winner():
    conn = get_db_connection()
    winners = conn.execute("""
        SELECT location, name, votes 
        FROM candidates 
        WHERE (location, votes) IN (
            SELECT location, MAX(votes) 
            FROM candidates 
            GROUP BY location
        )
        ORDER BY location
    """).fetchall()
    conn.close()

    if winners:
        results = {}
        for winner in winners:
            place = winner['location']
            candidate_info = f"{winner['name']} with {winner['votes']} votes"
            
            if place in results:
                results[place] += f", {candidate_info}"
            else:
                results[place] = candidate_info

        return jsonify({'message': 'Winners by place', 'results': results})  # ✅ JSON response
    else:
        return jsonify({'message': 'No votes cast.', 'results': {}})  # ✅ JSON response



@app.route('/reset_voting_page')
def reset_voting_page():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('reset_voting.html')
@app.route('/reset_voting', methods=['POST'])
def reset_voting():
    if not session.get('admin_logged_in'):
        return jsonify({'message': 'Unauthorized'}), 403
    conn = get_db_connection()
    try:
        # Start a transaction
        conn.execute('BEGIN TRANSACTION')
        # Clear all vote records
        conn.execute('DELETE FROM vote_records')
        # Reset user voting status
        conn.execute('UPDATE users SET has_voted = 0')
        # Reset candidate vote counts
        conn.execute('UPDATE candidates SET votes = 0')
        # Reset voting status
        conn.execute("UPDATE voting_status SET status = 'stopped', stop_time = NULL")
        # Commit all changes
        conn.commit()
        return jsonify({'message': 'Voting has been reset successfully. Voters can now vote again in the next voting session.'})
    except Exception as e:
        # If any error occurs, rollback all changes
        conn.rollback()
        print(f"Error in reset_voting: {e}")
        return jsonify({'message': 'An error occurred while resetting the voting system'}), 500
    finally:
        conn.close()
@app.route('/view_merkle_tree_page')
def view_merkle_tree_page():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    return render_template('view_merkle_tree.html')
@app.route('/get_merkle_tree')
def get_merkle_tree():
    try:
        # Import the function from init_merkle.py
        from init_merkle import generate_merkle_tree
        # Generate the tree
        result = generate_merkle_tree()
        if result['success']:
            return jsonify(result)
        else:
            return jsonify({'error': result['error']}), 500
    except Exception as e:
        print(f"Error in get_merkle_tree route: {e}")
        return jsonify({'error': 'Error generating Merkle Tree'}), 500
@app.route('/voter_view_results')
def voter_view_results():
    if 'voter_id' not in session:
        return redirect(url_for('voter_login'))
    conn = get_db_connection()
    try:
        # Fetch the current voting status
        voting_status = conn.execute('SELECT status FROM voting_status').fetchone()['status']
        # Fetch results (always available)
        results = conn.execute('SELECT name, votes, location FROM candidates').fetchall()
        results_list = [dict(row) for row in results]
        # Fetch the winner only if voting is stopped
        winner = None
        if voting_status == 'stopped':
            winner = conn.execute('''
                SELECT name, votes, location 
                FROM candidates 
                ORDER BY votes DESC 
                LIMIT 1
            ''').fetchone()
        # Pass is_admin=False to indicate the user is a voter
        return render_template('view_results.html', results=results_list, winner=winner, voting_status=voting_status, is_admin=False)
    except Exception as e:
        print(f"Error in voter_view_results: {e}")
        return jsonify({'error': 'Error fetching results'}), 500
    finally:
        conn.close()
@app.route('/verify_vote_dashboard')
def verify_vote_dashboard():
    if 'voter_id' not in session:
        return redirect(url_for('voter_login'))
    hash_value = request.args.get('hash')
    token_number = request.args.get('token')
    if not hash_value or not token_number:
        return jsonify({'success': False, 'message': 'Hash and token are required'}), 400
    conn = get_db_connection()
    try:
        # Fetch the vote record based on hash and token
        vote_record = conn.execute('''
            SELECT vote_time, candidate_name 
            FROM vote_records 
            WHERE hash_value = ? AND token_number = ?
        ''', (hash_value, token_number)).fetchone()
        if not vote_record:
            return jsonify({'success': False, 'message': 'No vote found with these credentials'}), 404
        # Fetch the current vote count for the candidate
        candidate_votes = conn.execute('''
            SELECT votes 
            FROM candidates 
            WHERE name = ?
        ''', (vote_record['candidate_name'],)).fetchone()
        if not candidate_votes:
            return jsonify({'success': False, 'message': 'Candidate not found'}), 404
        return render_template('verify_vote_dashboard.html', 
                              vote_time=vote_record['vote_time'], 
                              candidate_name=vote_record['candidate_name'], 
                              candidate_votes=candidate_votes['votes'])
    except Exception as e:
        print(f"Error in verify_vote_dashboard: {e}")
        return jsonify({'success': False, 'message': 'An error occurred'}), 500
    finally:
        conn.close()
@app.route('/admin_dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('index'))
    conn = get_db_connection()
    try:
        # Calculate the timestamp for the last 5 hours
        five_hours_ago = datetime.now() - timedelta(hours=5)
        # Fetch recent votes (within the last 5 hours)
        recent_votes = conn.execute('''
            SELECT 
                u.name AS voter_name, 
                v.candidate_name, 
                u.location AS voter_location, 
                c.location AS candidate_location, 
                c.votes AS candidate_votes, 
                v.vote_time, 
                v.token_number, 
                v.hash_value
            FROM 
                vote_records v
            JOIN 
                users u ON v.voter_id = u.voter_id
            JOIN 
                candidates c ON v.candidate_name = c.name
            WHERE 
                v.vote_time >= ?
            ORDER BY 
                v.vote_time DESC
        ''', (five_hours_ago,)).fetchall()
        # Convert the results to a list of dictionaries for easier rendering
        recent_votes_list = [dict(row) for row in recent_votes]
        return render_template('admin_dashboard.html', recent_votes=recent_votes_list)
    except Exception as e:
        print(f"Error in admin_dashboard: {e}")
        return jsonify({'error': 'Error fetching dashboard data'}), 500
    finally:
        conn.close()
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))
if __name__ == '__main__':
    app.run(debug=True)