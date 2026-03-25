# Firewall Request Dashboard

A web-based tool for managing and searching firewall opening requests from Excel files.

## Features

### Core Functionality
- **Excel Parsing**: Automatically reads firewall request Excel files (`SR{8-digit}-FSR_form.xlsx`) from the `sample_requests/` folder
- **Data Extraction**: Parses source, destination, port, and comment fields
- **Site Detection**: Automatically extracts site information (NJ, XH, JJ) from comments
- **One-to-Many Relationships**: Handles source-to-destination mappings (e.g., 3 sources × 5 destinations = 15 records)

### Search & Filter
- **General Search**: Search across all fields including IP addresses, ports, comments, and filenames
- **IP/CIDR Search**: 
  - Search by specific IP (e.g., `10.51.77.2`)
  - Search by CIDR range (e.g., `172.20.0.0/16`)
  - **Smart matching**: Searching `172.20.166.50` finds records with `172.20.166.0/24`
- **Specific Filters**:
  - Source IP or CIDR
  - Destination IP or CIDR
  - Port number
  - Site dropdown (NJ, XH, JJ)

### Refresh & Change Tracking
- **Refresh Button**: Click to detect new or modified Excel files
- **New Files Detection**: Shows which new FSR files have been added
- **Pending Review**: New records are held in pending state until confirmed
- **Confirm/Reject Workflow**: Review and approve or reject new rules before they become active
- **Persistent State**: Tracks known files and records across server restarts (`.firewall_state.json`, `.pending_records.json`)

### Statistics Dashboard
- Total confirmed records count
- Total request files
- Unique sources count
- Unique destinations count

## Project Structure

```
firewall_dashboard/
├── app.py                      # Flask backend API
├── static/
│   └── index.html              # Frontend UI
├── sample_requests/            # Excel firewall request files
│   ├── SR13056655-FSR_form.xlsx
│   ├── SR23738322-FSR_form.xlsx
│   └── ...
├── .firewall_state.json        # Persistent state for confirmed records
├── .pending_records.json       # Pending records awaiting confirmation
├── create_sample_data.py       # Script to generate sample data
└── README.md                   # This file
```

## Workflow: Review and Confirm New Rules

When new FSR files are added to the `sample_requests/` folder:

1. **Click "Refresh Data"**: The system detects new files and parses all records
2. **Pending Review Section Appears**: New records are shown in a yellow-themed section at the top
3. **Review Records**: Each record has a checkbox for selection
4. **Confirm or Reject**:
   - **Confirm All**: Add all pending records to the active dataset
   - **Confirm Selected**: Add only checked records to the active dataset
   - **Reject All**: Discard all pending records (they remain in Excel files)
   - **Reject Selected**: Discard only checked records
5. **Records Become Active**: Confirmed records appear in search results and statistics

This workflow ensures that new firewall rules are reviewed before becoming part of the active dataset.

## Running the Application

### Start the Server
```bash
python3 app.py --port 5001
```

Access the dashboard at: **http://localhost:5001**

### Generate Sample Data (Optional)
```bash
python3 create_sample_data.py
```

This creates 5 sample Excel files with random firewall requests for testing.

## API Endpoints

### GET `/api/stats`
Get statistics about firewall requests.

### GET `/api/files`
Get list of all firewall request Excel files.

### GET `/api/records`
Get all records from all firewall request files.

### GET `/api/search?q=<query>&source=<ip>&destination=<ip>&port=<port>&site=<site>`
Search records with various filters.

### POST `/api/refresh`
Refresh data and detect new/modified files. Returns newly added records as pending.

### GET `/api/pending`
Get all pending records waiting for confirmation.

### POST `/api/confirm`
Confirm pending records and add them to the active dataset.
- Body: `{"action": "all"}` or `{"action": "selected", "hashes": [...]}`

### POST `/api/reject`
Reject pending records (remove from pending without confirming).
- Body: `{"action": "all"}` or `{"action": "selected", "hashes": [...]}`

## Excel File Format

Each Excel file should have the following columns:
- **source**: Source IP address or CIDR (e.g., `10.0.0.1` or `10.0.0.0/24`)
- **destination**: Destination IP address or CIDR
- **port**: Port number or range (e.g., `443` or `8000-9000`)
- **comment**: Description including site tag (e.g., `Access from 10.0.0.1 to site:NJ`)

### Filename Format
Files must follow the naming convention: `SR{8-digit-number}-FSR_form.xlsx`
- Example: `SR12345678-FSR_form.xlsx`

## Adding New Firewall Requests

1. Place your Excel file in the `sample_requests/` folder
2. Click the **Refresh Data** button in the dashboard
3. New records appear in the **Pending Review** section (yellow background)
4. Review the new rules and select which ones to confirm
5. Click **Confirm All** or **Confirm Selected** to add them to the active dataset
6. Confirmed records now appear in search results and statistics

## Technology Stack

- **Backend**: Python 3, Flask, openpyxl (Excel parsing), ipaddress (IP/CIDR matching)
- **Frontend**: Vanilla JavaScript, CSS3 with animations
- **State Management**: JSON file-based persistence

## Tips

- **IP Range Search**: You can search for a specific IP within a CIDR range. For example, if you have a rule for `10.0.0.0/24`, searching for `10.0.0.50` will find it.
- **CIDR Search**: Searching with a CIDR like `172.20.0.0/16` will find all records where IPs fall within that range.
- **State Reset**: To reset change tracking, delete the `.firewall_state.json` file and refresh.
