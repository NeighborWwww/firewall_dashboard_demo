# Firewall Dashboard - Docker Migration & Upload Mode Guide

## What's New

### 1. Upload Mode
You can now upload FSR files directly through the web interface!

**Features:**
- Drag-and-drop or file selection
- Automatic validation of filename format (SR*-FSR_form.xlsx)
- Real-time upload progress
- Automatic record detection and pending review
- File management (view/delete uploaded files)

### 2. Docker Support
Complete Docker support for easy deployment:
- Pre-configured Dockerfile
- Docker Compose setup
- Persistent storage volumes
- Host directory mount for uploaded files

## Quick Start - Local Testing (Before Docker)

### Step 1: Stop Existing Server
```bash
# Find and kill existing server
pkill -f "python.*app.py"
```

### Step 2: Ensure Files Are in Place
```bash
# All Excel files should be in sample_requests/ directory
ls -la sample_requests/
```

### Step 3: Start Local Server
```bash
# From project root
python app.py --port 5001
```

### Step 4: Test Upload Functionality
1. Open http://localhost:5001
2. Look for "Upload FSR File" section at top
3. Click file input or drag a file
4. Select an `.xlsx` file named `SR*-FSR_form.xlsx`
5. Click "Upload File"
6. Watch upload status message
7. Check "Pending Review" section for new records

## Deployment to Docker

### Prerequisites
- Docker Desktop installed and running
- All Excel files in `sample_requests/` directory

### Automated Deployment

Run the deployment script:
```bash
./deploy-to-docker.sh
```

This will:
1. Build Docker image
2. Set up directories
3. Start container
4. Display access URL

### Manual Deployment

```bash
# Build image
docker compose build

# Start container
docker compose up -d

# View logs
docker compose logs -f

# Access dashboard
open http://localhost:8080
```

## File Upload Methods

### Method 1: Web Interface (NEW!)

**Steps:**
1. Navigate to http://localhost:8080 (or your configured port)
2. Locate "Upload FSR File" section below statistics
3. Click "Choose File" or drag file onto input area
4. Select your `SR*-FSR_form.xlsx` file
5. Click "Upload File" button
6. Wait for success message
7. New records appear in "Pending Review" section
8. Review and confirm records

**Validation:**
- File must be `.xlsx` format
- Filename must match pattern: `SR*-FSR_form.xlsx`
- Example valid names:
  - `SR12345678-FSR_form.xlsx`
  - `SR99882136-FSR_form.xlsx`

### Method 2: Direct File Copy

**From Host Machine:**
```bash
# Copy file to mounted directory
cp /path/to/SR12345678-FSR_form.xlsx ./sample_requests/

# Refresh in web UI
# Click "Refresh Data" button
```

**Using Docker Copy:**
```bash
# While container is running
docker cp SR12345678-FSR_form.xlsx firewall_dashboard:/app/sample_requests/

# Refresh in web UI
```

### Method 3: Volume Mount

The `sample_requests/` directory is automatically mounted. Any files placed there are detected on refresh.

```bash
# Create directory if needed
mkdir -p ./sample_requests

# Drop files in
cp *.xlsx ./sample_requests/

# Click "Refresh Data" in web UI
```

## Managing Uploaded Files

### View Files

Scroll to "Uploaded Files" section (below search filters) to see:
- Filename
- File size
- Record count
- Delete button

### Delete Files

**Via Web Interface:**
1. Scroll to "Uploaded Files" section
2. Click red "Delete" button next to file
3. Confirm deletion
4. Records from that file are removed from confirmed dataset

**Via Command Line:**
```bash
# Remove from host
rm ./sample_requests/SR12345678-FSR_form.xlsx

# Or from Docker
docker exec firewall_dashboard rm /app/sample_requests/SR12345678-FSR_form.xlsx

# Refresh in web UI
```

## Workflow with Upload Mode

### Typical Workflow:

1. **Upload File**
   - Use web interface or copy file
   - System detects new records automatically

2. **Review Pending Records**
   - New rules appear in "Pending Review" section (yellow box)
   - Review each rule or select all
   - Check for duplicate warnings

3. **Confirm or Reject**
   - Click "Confirm All" to approve all pending
   - Or use checkboxes + "Confirm Selected"
   - Reject unwanted rules

4. **Search and Filter**
   - Confirmed records appear in main table
   - Use site filter, search, pagination
   - Export to CSV if needed

5. **Manage Files**
   - View all uploaded files
   - Delete old/incorrect files
   - Track which file each record came from

## API Endpoints

### Upload File
```http
POST /api/upload
Content-Type: multipart/form-data

Request:
- file: <Excel file>

Response (Success):
{
  "success": true,
  "filename": "SR12345678-FSR_form.xlsx",
  "record_count": 15,
  "size": 5024,
  "new_records_count": 15
}

Response (Error):
{
  "success": false,
  "error": "Invalid filename format"
}
```

### Delete File
```http
DELETE /api/files/SR12345678-FSR_form.xlsx

Response:
{
  "success": true,
  "filename": "SR12345678-FSR_form.xlsx",
  "records_removed": 15
}
```

### List Files
```http
GET /api/files

Response:
{
  "files": [
    {
      "filename": "SR12345678-FSR_form.xlsx",
      "size": 5024,
      "record_count": 15
    }
  ]
}
```

## Troubleshooting

### Upload Fails

**Error: "Invalid filename"**
- Ensure filename matches `SR*-FSR_form.xlsx` pattern
- Examples: `SR12345678-FSR_form.xlsx`, `SR99882136-FSR_form.xlsx`

**Error: "File already exists"**
- Delete existing file first via "Uploaded Files" section
- Or rename the new file

**Error: "Only .xlsx files allowed"**
- Convert file to Excel `.xlsx` format
- `.xls` or other formats not supported

### Docker Issues

**Container won't start:**
```bash
# Check logs
docker compose logs

# Common fix - rebuild
docker compose down
docker compose build --no-cache
docker compose up -d
```

**Files not detected:**
```bash
# Verify files in container
docker exec firewall_dashboard ls -la /app/sample_requests/

# Force refresh
# Click "Refresh Data" in web UI
```

**Port conflict:**
```yaml
# Edit docker-compose.yml
ports:
  - "8081:5000"  # Change 8080 to 8081
```

### Missing Records

**After upload:**
1. Check upload success message
2. Look for "Pending Review" section
3. Confirm pending records to add to main dataset

**After refresh:**
1. Ensure files are in correct directory
2. Click "Refresh Data" button
3. Check for new files in "Uploaded Files" section

## Data Persistence

Your data persists across container restarts:

- **Confirmed records**: Stored in `.firewall_state.json` (Docker volume)
- **Pending records**: Stored in `.pending_records.json` (Docker volume)
- **Uploaded files**: Stored in `./sample_requests/` (host directory)

**Backup:**
```bash
# Backup state
docker run --rm \
  -v firewall_dashboard_app_state:/source \
  alpine tar czf /tmp/state_backup.tar.gz -C /source .

# Backup files
tar czf /tmp/files_backup.tar.gz ./sample_requests/
```

## Security Notes

- Container runs as non-root user
- File uploads validated for type and name
- Only accept files from trusted sources
- Consider adding authentication for production
- Keep Docker updated

## Configuration Options

### Change Port
Edit `docker-compose.yml`:
```yaml
ports:
  - "CUSTOM_PORT:5000"
```

### Change Upload Directory
Edit `docker-compose.yml`:
```yaml
volumes:
  - ./YOUR_DIRECTORY:/app/sample_requests
```

### Environment Variables
```yaml
environment:
  - FLASK_APP=app.py
  - FLASK_ENV=production
  # Add custom variables here
```

## Next Steps

1. **Test Locally First**
   - Run `python app.py --port 5001`
   - Test upload functionality
   - Verify everything works

2. **Deploy to Docker**
   - Run `./deploy-to-docker.sh`
   - Access at http://localhost:8080
   - Migrate existing files

3. **Set Up Regular Use**
   - Train users on upload process
   - Establish file naming conventions
   - Set up backup procedures

4. **Production Considerations**
   - Add authentication
   - Set up reverse proxy (nginx)
   - Configure SSL/TLS
   - Implement monitoring
   - Regular backups

## Support Commands

```bash
# View logs
docker compose logs -f

# Check container status
docker compose ps

# Restart service
docker compose restart

# Rebuild image
docker compose build --no-cache

# Access container shell
docker exec -it firewall_dashboard bash

# View uploaded files in container
docker exec firewall_dashboard ls -la /app/sample_requests/

# Clean up everything (WARNING: removes volumes!)
docker compose down -v
```

## Changelog

### Version 2.0 (Current)
- ✅ Added web-based file upload
- ✅ Added file management (view/delete)
- ✅ Added Docker support
- ✅ Improved validation and error handling
- ✅ Enhanced UI with upload section
- ✅ Auto-detection of new records on upload

### Version 1.0
- Basic firewall request management
- Search and filter functionality
- Site-based filtering
- Pagination
- CSV export
- Duplicate detection
- Pending review workflow
