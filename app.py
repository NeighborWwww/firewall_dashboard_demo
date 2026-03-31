#!/usr/bin/env python3
"""Firewall Request Management Tool - Backend API."""

import os
import ipaddress
import hashlib
import json
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import openpyxl

app = Flask(__name__, static_folder='static')
CORS(app)

# Configuration
SAMPLE_REQUESTS_DIR = os.path.join(os.path.dirname(__file__), 'sample_requests')
STATE_FILE = os.path.join(os.path.dirname(__file__), '.firewall_state.json')
PENDING_FILE = os.path.join(os.path.dirname(__file__), '.pending_records.json')

# In-memory state (will be persisted to file)
_known_files = {}
_known_records = set()
_pending_records = []  # Records waiting for confirmation
_statuses = {}  # Maps filenames to status strings

def load_state():
    """Load known files and records state from disk."""
    global _known_files, _known_records, _pending_records, _statuses
    try:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r') as f:
                state = json.load(f)
                _known_files = state.get('files', {})
                _known_records = set(state.get('records', []))
                _statuses = state.get('statuses', {})
        
        # Load pending records
        if os.path.exists(PENDING_FILE):
            with open(PENDING_FILE, 'r') as f:
                _pending_records = json.load(f)
    except Exception as e:
        print(f"Error loading state: {e}")
        _known_files = {}
        _known_records = set()
        _pending_records = []
        _statuses = {}

def save_state():
    """Save known files and records state to disk."""
    try:
        state = {
            'files': _known_files,
            'records': list(_known_records),
            'statuses': _statuses
        }
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        print(f"Error saving state: {e}")

def save_pending_records():
    """Save pending records to disk."""
    try:
        with open(PENDING_FILE, 'w') as f:
            json.dump(_pending_records, f, indent=2)
    except Exception as e:
        print(f"Error saving pending records: {e}")

def get_record_hash(record):
    """Create a unique hash for a record to track changes."""
    content = f"{record['filename']}|{record['source']}|{record['destination']}|{record['port']}"
    return hashlib.md5(content.encode()).hexdigest()

def ip_network_overlap(ip1_str, ip2_str):
    """Check if two IP addresses or CIDR ranges overlap."""
    try:
        # Parse as networks (handles both single IPs and CIDR)
        if '/' not in ip1_str:
            net1 = ipaddress.ip_network(ip1_str + '/32', strict=False)
        else:
            net1 = ipaddress.ip_network(ip1_str, strict=False)
        
        if '/' not in ip2_str:
            net2 = ipaddress.ip_network(ip2_str + '/32', strict=False)
        else:
            net2 = ipaddress.ip_network(ip2_str, strict=False)
        
        # Check if networks overlap
        return net1.overlaps(net2)
    except ValueError:
        return False

def find_duplicate_rules(records):
    """Find duplicate rules based on source/destination/port overlap.
    
    Two rules are duplicates if:
    - Source IPs/CIDRs overlap
    - Destination IPs/CIDRs are the same or overlap
    - Ports are the same
    
    Returns list of duplicate pairs with their hashes.
    """
    duplicates = []
    seen_pairs = set()
    
    for i, rec1 in enumerate(records):
        for j, rec2 in enumerate(records):
            if i >= j:
                continue
            
            # Skip if same record
            hash1 = rec1.get('_hash', get_record_hash(rec1))
            hash2 = rec2.get('_hash', get_record_hash(rec2))
            
            # Create pair key to avoid duplicates
            pair_key = tuple(sorted([hash1, hash2]))
            if pair_key in seen_pairs:
                continue
            
            # Check if ports match
            if rec1['port'] != rec2['port']:
                continue
            
            # Check if destinations match exactly (or overlap)
            if not ip_network_overlap(rec1['destination'], rec2['destination']):
                continue
            
            # Check if sources overlap
            if not ip_network_overlap(rec1['source'], rec2['source']):
                continue
            
            # Found a duplicate pair
            seen_pairs.add(pair_key)
            duplicates.append({
                'hash1': hash1,
                'hash2': hash2,
                'record1': rec1,
                'record2': rec2,
                'reason': get_duplicate_reason(rec1, rec2)
            })
    
    return duplicates

def get_duplicate_reason(rec1, rec2):
    """Get human-readable reason for why two rules are duplicates."""
    reasons = []
    
    if rec1['source'] != rec2['source']:
        if ip_network_overlap(rec1['source'], rec2['source']):
            reasons.append(f"Source overlap: {rec1['source']} ↔ {rec2['source']}")
    
    if rec1['destination'] == rec2['destination']:
        reasons.append(f"Same destination: {rec1['destination']}")
    elif ip_network_overlap(rec1['destination'], rec2['destination']):
        reasons.append(f"Destination overlap: {rec1['destination']} ↔ {rec2['destination']}")
    
    if rec1['port'] == rec2['port']:
        reasons.append(f"Same port: {rec1['port']}")
    
    return "; ".join(reasons)

# Load state on startup
load_state()

def parse_excel_file(filepath):
    """Parse a firewall request Excel file and return structured data."""
    try:
        wb = openpyxl.load_workbook(filepath)
        ws = wb.active
        
        records = []
        headers = None
        
        for row_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
            if row_idx == 1:
                headers = row
                continue
            
            if all(cell is None for cell in row):
                continue
                
            source = str(row[0]) if row[0] else ''
            destination = str(row[1]) if row[1] else ''
            port = str(row[2]) if row[2] else ''
            comment = str(row[3]) if row[3] else ''
            
            # Extract site from comment
            site = None
            if 'site:' in comment:
                site_start = comment.find('site:')
                site_end = comment.find(',', site_start)
                if site_end == -1:
                    site_end = len(comment)
                site = comment[site_start:site_end].strip()
            
            records.append({
                'source': source,
                'destination': destination,
                'port': port,
                'comment': comment,
                'site': site
            })
        
        return records
    except Exception as e:
        print(f"Error parsing {filepath}: {e}")
        return []

def extract_site_from_comment(comment):
    """Extract site information from comment field."""
    if 'site:' in comment:
        site_start = comment.find('site:')
        site_end = comment.find(',', site_start)
        if site_end == -1:
            site_end = len(comment)
        return comment[site_start:site_end].strip()
    return None

def ip_in_network(ip_str, network_str):
    """Check if an IP address is within a network/CIDR block."""
    try:
        # Handle single IPs
        if '/' not in network_str:
            return ip_str == network_str
        
        # Handle CIDR notation
        ip = ipaddress.ip_address(ip_str.split('/')[0])  # Remove CIDR if present
        network = ipaddress.ip_network(network_str, strict=False)
        return ip in network
    except ValueError:
        return False

def search_ip_in_record(ip_str, record):
    """Search if an IP matches source or destination (including CIDR ranges)."""
    ip_str = ip_str.strip()
    
    # Check source
    if ip_in_network(ip_str, record['source']):
        return True
    
    # Check destination
    if ip_in_network(ip_str, record['destination']):
        return True
    
    # Also check reverse: if the search IP is a range that contains the record's IP
    try:
        if '/' in ip_str:
            search_network = ipaddress.ip_network(ip_str, strict=False)
            
            # Check if record's source IP is in the search network
            source_ip = record['source'].split('/')[0]
            try:
                if ipaddress.ip_address(source_ip) in search_network:
                    return True
            except:
                pass
            
            # Check if record's destination IP is in the search network
            dest_ip = record['destination'].split('/')[0]
            try:
                if ipaddress.ip_address(dest_ip) in search_network:
                    return True
            except:
                pass
    except:
        pass
    
    return False

@app.route('/')
def index():
    """Serve the main HTML page."""
    return send_from_directory('static', 'index.html')

@app.route('/api/files', methods=['GET'])
def get_files():
    """Get list of all firewall request Excel files."""
    files = []
    
    if not os.path.exists(SAMPLE_REQUESTS_DIR):
        return jsonify({'files': [], 'error': 'Sample requests directory not found'})
    
    for filename in os.listdir(SAMPLE_REQUESTS_DIR):
        if filename.endswith('.xlsx') and filename.startswith('SR') and '-FSR_form.xlsx' in filename:
            filepath = os.path.join(SAMPLE_REQUESTS_DIR, filename)
            file_size = os.path.getsize(filepath)
            
            # Parse to get record count
            records = parse_excel_file(filepath)
            
            files.append({
                'filename': filename,
                'filepath': filepath,
                'size': file_size,
                'record_count': len(records)
            })
    
    return jsonify({'files': sorted(files, key=lambda x: x['filename'])})

@app.route('/api/search', methods=['GET'])
def search_records():
    """Search records by various criteria including IP addresses."""
    query = request.args.get('q', '').strip()
    source_filter = request.args.get('source', '').strip()
    destination_filter = request.args.get('destination', '').strip()
    port_filter = request.args.get('port', '').strip()
    site_filter = request.args.get('site', '').strip()
    filename_filter = request.args.get('filename', '').strip()
    
    all_records_response = get_records()
    all_records_data = all_records_response.get_json()
    records = all_records_data['records']
    
    filtered_records = []
    
    for record in records:
        match = True
        
        # General search query
        if query:
            query_lower = query.lower()
            general_match = (
                query_lower in record['source'].lower() or
                query_lower in record['destination'].lower() or
                query_lower in record['port'].lower() or
                query_lower in record['comment'].lower() or
                query_lower in record.get('filename', '').lower()
            )
            
            # Special handling for IP address search (including CIDR)
            if not general_match and ('.' in query):
                if search_ip_in_record(query, record):
                    general_match = True
            
            if not general_match:
                match = False
        
        # Specific filters
        if match and source_filter:
            if source_filter.lower() not in record['source'].lower():
                # Try IP matching
                if not search_ip_in_record(source_filter, {'source': source_filter, 'destination': record['source']}):
                    match = False
        
        if match and destination_filter:
            if destination_filter.lower() not in record['destination'].lower():
                # Try IP matching
                if not search_ip_in_record(destination_filter, {'source': destination_filter, 'destination': record['destination']}):
                    match = False
        
        if match and port_filter:
            if port_filter.lower() not in record['port'].lower():
                match = False
        
        if match and site_filter:
            record_site = record.get('site', '')
            if site_filter.lower() not in (record_site or '').lower():
                match = False
        
        if match and filename_filter:
            if filename_filter.lower() not in record.get('filename', '').lower():
                match = False
        
        if match:
            filtered_records.append(record)
    
    return jsonify({
        'records': filtered_records,
        'total': len(filtered_records),
        'query': query
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get statistics about firewall requests."""
    # Get ALL confirmed records (not paginated)
    records = get_confirmed_records()
    
    # Count by site
    site_counts = {}
    for record in records:
        site = record.get('site', 'Unknown')
        site_counts[site] = site_counts.get(site, 0) + 1
    
    # Count by file
    file_counts = {}
    for record in records:
        filename = record.get('filename', 'Unknown')
        file_counts[filename] = file_counts.get(filename, 0) + 1
    
    # Unique sources and destinations
    unique_sources = set(r['source'] for r in records)
    unique_destinations = set(r['destination'] for r in records)
    
    # Convert to regular dicts with string keys to avoid sorting issues with None
    response_data = {
        'total_records': len(records),
        'total_files': len(file_counts),
        'unique_sources': len(unique_sources),
        'unique_destinations': len(unique_destinations),
        'by_site': {str(k): v for k, v in site_counts.items()},
        'by_file': {str(k): v for k, v in file_counts.items()}
    }
    
    return jsonify(response_data)

@app.route('/api/refresh', methods=['POST'])
def refresh_data():
    """Refresh data and detect new files/records."""
    global _known_files, _known_records, _pending_records
    
    # Get current files
    current_files = {}
    if os.path.exists(SAMPLE_REQUESTS_DIR):
        for filename in os.listdir(SAMPLE_REQUESTS_DIR):
            if filename.endswith('.xlsx') and filename.startswith('SR') and '-FSR_form.xlsx' in filename:
                filepath = os.path.join(SAMPLE_REQUESTS_DIR, filename)
                file_mtime = os.path.getmtime(filepath)
                current_files[filename] = {
                    'filepath': filepath,
                    'mtime': file_mtime
                }
    
    # Detect new files
    new_files = []
    modified_files = []
    
    for filename, file_info in current_files.items():
        if filename not in _known_files:
            new_files.append(filename)
        elif file_info['mtime'] > _known_files[filename].get('mtime', 0):
            modified_files.append(filename)
    
    # Get all current records (confirmed only)
    confirmed_records = get_confirmed_records()
    
    # Get files data
    files_response = get_files()
    files_data = files_response.get_json()
    
    # Detect new records - add to pending instead of known
    new_records = []
    existing_hashes = set(get_record_hash(r) for r in confirmed_records)
    pending_hashes = set(get_record_hash(r) for r in _pending_records)
    
    for file_info in files_data['files']:
        records = parse_excel_file(file_info['filepath'])
        for record in records:
            record['filename'] = file_info['filename']
            record_hash = get_record_hash(record)
            
            # Check if it's a new record (not in confirmed or pending)
            if record_hash not in existing_hashes and record_hash not in pending_hashes:
                # Add to pending with timestamp
                pending_record = record.copy()
                pending_record['_hash'] = record_hash
                pending_record['_added_at'] = str(__import__('datetime').datetime.now())
                _pending_records.append(pending_record)
                new_records.append(record)
    
    # Update known files
    for filename, file_info in current_files.items():
        _known_files[filename] = {
            'filepath': file_info['filepath'],
            'mtime': file_info['mtime']
        }
    
    # Save state and pending records
    save_state()
    save_pending_records()
    
    return jsonify({
        'success': True,
        'new_files': new_files,
        'modified_files': modified_files,
        'new_records': new_records,
        'new_records_count': len(new_records),
        'pending_count': len(_pending_records),
        'total_records': len(confirmed_records)
    })

def get_confirmed_records():
    """Get all confirmed records from all files."""
    # If no known records, return empty (nothing confirmed yet)
    if not _known_records:
        return []
    
    all_records = []
    files_response = get_files()
    files_data = files_response.get_json()
    
    for file_info in files_data['files']:
        records = parse_excel_file(file_info['filepath'])
        for record in records:
            record['filename'] = file_info['filename']
            record_hash = get_record_hash(record)
            
            # Only include if hash is in known records
            if record_hash in _known_records:
                all_records.append(record)
    
    return all_records

@app.route('/api/pending', methods=['GET'])
def get_pending_records():
    """Get all pending records waiting for confirmation."""
    return jsonify({
        'records': _pending_records,
        'count': len(_pending_records)
    })

@app.route('/api/confirm', methods=['POST'])
def confirm_records():
    """Confirm pending records and add them to the main dataset."""
    global _pending_records, _known_records
    
    data = request.get_json() or {}
    action = data.get('action', 'all')  # 'all' or 'selected'
    selected_hashes = data.get('hashes', [])
    
    if action == 'all':
        # Confirm all pending records
        for record in _pending_records:
            _known_records.add(record['_hash'])
        confirmed_count = len(_pending_records)
        _pending_records = []
    else:
        # Confirm selected records
        new_pending = []
        confirmed_count = 0
        for record in _pending_records:
            if record['_hash'] in selected_hashes:
                _known_records.add(record['_hash'])
                confirmed_count += 1
            else:
                new_pending.append(record)
        _pending_records = new_pending
    
    # Save state
    save_state()
    save_pending_records()
    
    return jsonify({
        'success': True,
        'confirmed_count': confirmed_count,
        'remaining_pending': len(_pending_records)
    })

@app.route('/api/reject', methods=['POST'])
def reject_records():
    """Reject pending records (remove them from pending)."""
    global _pending_records
    
    data = request.get_json() or {}
    action = data.get('action', 'all')  # 'all' or 'selected'
    selected_hashes = data.get('hashes', [])
    
    if action == 'all':
        rejected_count = len(_pending_records)
        _pending_records = []
    else:
        # Remove selected records from pending
        original_count = len(_pending_records)
        _pending_records = [r for r in _pending_records if r['_hash'] not in selected_hashes]
        rejected_count = original_count - len(_pending_records)
    
    # Save pending records
    save_pending_records()
    
    return jsonify({
        'success': True,
        'rejected_count': rejected_count,
        'remaining_pending': len(_pending_records)
    })

@app.route('/api/records', methods=['GET'])
def get_records():
    """Get all confirmed records from all firewall request files with pagination."""
    confirmed_records = get_confirmed_records()
    
    # Get pagination parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # Limit per_page to prevent abuse
    per_page = min(per_page, 100)
    
    # Calculate pagination
    total = len(confirmed_records)
    start = (page - 1) * per_page
    end = start + per_page
    
    # Get paginated records
    paginated_records = confirmed_records[start:end]
    
    return jsonify({
        'records': paginated_records,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    })

@app.route('/api/export', methods=['GET'])
def export_records():
    """Export records as CSV file."""
    import csv
    from io import StringIO
    
    # Get all confirmed records
    confirmed_records = get_confirmed_records()
    
    # Get optional filters
    query = request.args.get('q', '').strip()
    source_filter = request.args.get('source', '').strip()
    destination_filter = request.args.get('destination', '').strip()
    port_filter = request.args.get('port', '').strip()
    site_filter = request.args.get('site', '').strip()
    
    # Apply filters if provided
    records = confirmed_records
    if query or source_filter or destination_filter or port_filter or site_filter:
        filtered = []
        for record in confirmed_records:
            match = True
            
            if query:
                query_lower = query.lower()
                if not (query_lower in record['source'].lower() or
                       query_lower in record['destination'].lower() or
                       query_lower in record['port'].lower() or
                       query_lower in record['comment'].lower() or
                       query_lower in record.get('filename', '').lower()):
                    match = False
            
            if match and source_filter and source_filter.lower() not in record['source'].lower():
                match = False
            
            if match and destination_filter and destination_filter.lower() not in record['destination'].lower():
                match = False
            
            if match and port_filter and port_filter.lower() not in record['port'].lower():
                match = False
            
            if match and site_filter:
                record_site = record.get('site', '')
                if site_filter.lower() not in (record_site or '').lower():
                    match = False
            
            if match:
                filtered.append(record)
        records = filtered
    
    # Create CSV
    output = StringIO()
    fieldnames = ['filename', 'source', 'destination', 'port', 'site', 'comment']
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(records)
    
    # Create response
    from flask import make_response
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=firewall_rules.csv'
    
    return response

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload a new firewall request Excel file."""
    import shutil
    from werkzeug.utils import secure_filename
    
    # Check if file is present in request
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    # Validate file type
    if not file.filename.endswith('.xlsx'):
        return jsonify({'success': False, 'error': 'Only .xlsx files are allowed'}), 400
    
    # Validate filename format (SR*-FSR_form.xlsx)
    if not ('SR' in file.filename and '-FSR_form.xlsx' in file.filename):
        return jsonify({'success': False, 'error': 'Filename must match pattern: SR*-FSR_form.xlsx'}), 400
    
    # Secure the filename
    filename = secure_filename(file.filename)
    
    # Ensure sample_requests directory exists
    os.makedirs(SAMPLE_REQUESTS_DIR, exist_ok=True)
    
    # Save the file
    filepath = os.path.join(SAMPLE_REQUESTS_DIR, filename)
    
    # Check if file already exists
    if os.path.exists(filepath):
        return jsonify({
            'success': False, 
            'error': 'File already exists',
            'filename': filename
        }), 409
    
    try:
        file.save(filepath)
        
        # Parse the file to get record count
        records = parse_excel_file(filepath)
        
        # Auto-refresh to detect new records
        refresh_response = refresh_data()
        refresh_data_response = refresh_response.get_json()
        
        return jsonify({
            'success': True,
            'filename': filename,
            'filepath': filepath,
            'record_count': len(records),
            'size': os.path.getsize(filepath),
            'new_records_count': refresh_data_response.get('new_records_count', 0)
        })
    except Exception as e:
        # Clean up if save failed
        if os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/files/<filename>', methods=['DELETE'])
def delete_file(filename):
    """Delete a firewall request file."""
    import os
    
    # Secure the filename
    filename = secure_filename(filename)
    filepath = os.path.join(SAMPLE_REQUESTS_DIR, filename)
    
    # Check if file exists
    if not os.path.exists(filepath):
        return jsonify({'success': False, 'error': 'File not found'}), 404
    
    try:
        # Remove file records from known records
        files_response = get_files()
        files_data = files_response.get_json()
        
        records_to_remove = []
        for file_info in files_data['files']:
            if file_info['filename'] == filename:
                records = parse_excel_file(file_info['filepath'])
                for record in records:
                    record['filename'] = filename
                    record_hash = get_record_hash(record)
                    if record_hash in _known_records:
                        records_to_remove.append(record_hash)
        
        # Remove records from known records
        for record_hash in records_to_remove:
            _known_records.discard(record_hash)
        
        # Delete the file
        os.remove(filepath)
        
        # Update known files
        if filename in _known_files:
            del _known_files[filename]
        
        # Save state
        save_state()
        
        return jsonify({
            'success': True,
            'filename': filename,
            'records_removed': len(records_to_remove)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/duplicates', methods=['GET'])
def get_duplicates():
    """Find duplicate rules in confirmed and pending records."""
    # Get all records (confirmed + pending)
    all_records = get_confirmed_records() + _pending_records
    
    # Find duplicates
    duplicate_pairs = find_duplicate_rules(all_records)
    
    # Build a map of hash -> duplicate info
    duplicate_map = {}
    for pair in duplicate_pairs:
        hash1, hash2 = pair['hash1'], pair['hash2']
        
        if hash1 not in duplicate_map:
            duplicate_map[hash1] = {
                'is_duplicate': True,
                'duplicate_of': [],
                'reason': []
            }
        duplicate_map[hash1]['duplicate_of'].append(hash2)
        duplicate_map[hash1]['reason'].append(pair['reason'])
        
        if hash2 not in duplicate_map:
            duplicate_map[hash2] = {
                'is_duplicate': True,
                'duplicate_of': [],
                'reason': []
            }
        duplicate_map[hash2]['duplicate_of'].append(hash1)
        duplicate_map[hash2]['reason'].append(pair['reason'])
    
    return jsonify({
        'duplicate_pairs': duplicate_pairs,
        'duplicate_count': len(duplicate_pairs),
        'affected_records': len(duplicate_map),
        'duplicates': duplicate_map
    })


@app.route('/submissions')
def submissions_page():
    """Serve the submissions page."""
    return send_from_directory('static', 'submissions.html')


@app.route('/api/submissions', methods=['GET'])
def get_submissions():
    """List all uploaded SR files with metadata."""
    try:
        submissions = []
        
        if not os.path.exists(SAMPLE_REQUESTS_DIR):
            return jsonify({'submissions': [], 'count': 0, 'error': 'Sample requests directory not found'})
        
        for filename in os.listdir(SAMPLE_REQUESTS_DIR):
            if filename.endswith('.xlsx') and filename.startswith('SR') and '-FSR_form.xlsx' in filename:
                filepath = os.path.join(SAMPLE_REQUESTS_DIR, filename)
                
                # Extract SR number from filename (e.g., SR11223344-FSR_form.xlsx -> SR11223344)
                sr_number = filename.split('-')[0] if '-' in filename else filename.replace('.xlsx', '')
                
                # Get file metadata
                size_bytes = os.path.getsize(filepath)
                mtime = os.path.getmtime(filepath)
                upload_time = datetime.fromtimestamp(mtime).isoformat()
                
                # Parse file to count records
                records = parse_excel_file(filepath)
                record_count = len(records)
                
                # Get status from state (default to 'submitted')
                status = _statuses.get(filename, 'submitted')
                
                submissions.append({
                    'filename': filename,
                    'filepath': f'sample_requests/{filename}',
                    'sr_number': sr_number,
                    'size_bytes': size_bytes,
                    'record_count': record_count,
                    'upload_time': upload_time,
                    'status': status
                })
        
        # Sort by modification time (newest first)
        submissions.sort(key=lambda x: x['upload_time'], reverse=True)
        
        return jsonify({
            'submissions': submissions,
            'count': len(submissions)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/submissions/<filename>/details', methods=['GET'])
def get_submission_details(filename):
    """Get parsed rules for a specific file."""
    try:
        # Validate filename
        if not filename.endswith('.xlsx') or not filename.startswith('SR') or '-FSR_form.xlsx' not in filename:
            return jsonify({'error': 'Invalid filename format'}), 400
        
        filepath = os.path.join(SAMPLE_REQUESTS_DIR, filename)
        
        # Check if file exists
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        # Extract SR number from filename
        sr_number = filename.split('-')[0] if '-' in filename else filename.replace('.xlsx', '')
        
        # Parse the Excel file
        records = parse_excel_file(filepath)
        
        # Add filename to each record
        for record in records:
            record['filename'] = filename
        
        return jsonify({
            'filename': filename,
            'sr_number': sr_number,
            'records': records,
            'record_count': len(records)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/submissions/<filename>/status', methods=['GET'])
def get_submission_status(filename):
    """Get the status of a specific submission."""
    try:
        # Validate filename
        if not filename.endswith('.xlsx') or not filename.startswith('SR') or '-FSR_form.xlsx' not in filename:
            return jsonify({'error': 'Invalid filename format'}), 400
        
        status = _statuses.get(filename, 'submitted')
        return jsonify({'filename': filename, 'status': status})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/submissions/<filename>/status', methods=['PUT'])
def update_submission_status(filename):
    """Update the status of a specific submission."""
    global _statuses
    
    try:
        # Validate filename
        if not filename.endswith('.xlsx') or not filename.startswith('SR') or '-FSR_form.xlsx' not in filename:
            return jsonify({'error': 'Invalid filename format'}), 400
        
        # Validate the file exists
        filepath = os.path.join(SAMPLE_REQUESTS_DIR, filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        data = request.get_json()
        if not data or 'status' not in data:
            return jsonify({'error': 'Status is required'}), 400
        
        new_status = data.get('status', '').lower()
        
        valid_statuses = ['submitted', 'implementing', 'validating', 'completed']
        if new_status not in valid_statuses:
            return jsonify({'error': f'Invalid status. Must be one of: {valid_statuses}'}), 400
        
        _statuses[filename] = new_status
        save_state()
        
        return jsonify({
            'filename': filename,
            'status': new_status,
            'message': 'Status updated'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    import sys
    
    # Parse command line arguments for port
    port = 5000
    for i, arg in enumerate(sys.argv):
        if arg == '--port' and i + 1 < len(sys.argv):
            try:
                port = int(sys.argv[i + 1])
            except ValueError:
                pass
    
    print("Starting Firewall Request Management Tool...")
    print(f"Sample requests directory: {SAMPLE_REQUESTS_DIR}")
    print(f"Access the dashboard at: http://localhost:{port}")
    app.run(debug=True, host='0.0.0.0', port=port)
