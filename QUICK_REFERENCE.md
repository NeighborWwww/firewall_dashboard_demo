# Firewall Dashboard - Quick Reference

## 🚀 Quick Start

### Local Testing
```bash
# Stop existing server
pkill -f "python.*app.py"

# Start server
python app.py --port 5001

# Open browser
open http://localhost:5001
```

### Docker Deployment
```bash
# One-command deploy
./deploy-to-docker.sh

# Or manual
docker compose build
docker compose up -d

# Access
open http://localhost:8080
```

## 📤 Upload Files

### Method 1: Web Interface (NEW!)
1. Go to dashboard
2. Find "Upload FSR File" section
3. Select file (`SR*-FSR_form.xlsx`)
4. Click "Upload File"
5. Review pending records
6. Confirm to add to dataset

### Method 2: Copy Files
```bash
# Copy to mounted directory
cp SR*.xlsx ./sample_requests/

# Refresh in web UI
# Click "Refresh Data"
```

## 🗂️ Manage Files

### View Uploaded Files
- Scroll to "Uploaded Files" section
- See filename, size, record count
- Delete button for each file

### Delete File
```bash
# Via web UI
# Click "Delete" button next to file

# Via command line
rm ./sample_requests/SR*.xlsx
# Then refresh in web UI
```

## 🔄 Workflow

1. **Upload** → File via web or copy
2. **Review** → Check "Pending Review" section
3. **Confirm** → Approve new records
4. **Search** → Use filters and search
5. **Export** → Download as CSV

## 🔧 Common Commands

### Docker
```bash
# Logs
docker compose logs -f

# Status
docker compose ps

# Restart
docker compose restart

# Rebuild
docker compose build --no-cache

# Shell access
docker exec -it firewall_dashboard bash
```

### Local Server
```bash
# Start
python app.py --port 5001

# Kill
pkill -f "python.*app.py"
```

### File Management
```bash
# List uploaded files
ls -la sample_requests/

# Backup files
tar czf backup.tar.gz sample_requests/

# Clean all
rm sample_requests/*.xlsx
```

## 📊 Features

### Search & Filter
- General search (IP, port, comment, filename)
- Source IP filter
- Destination IP filter  
- Port filter
- Site filter (NJ/XH/JJ)
- Pagination (10/20/50 per page)

### Export
- CSV export with current filters
- Download button at top of results

### Duplicate Detection
- Automatic CIDR overlap detection
- Warning badges on duplicate rules
- Detailed duplicate reasons

### Pending Review
- New records held for approval
- Select all or individual records
- Confirm or reject actions

## ⚙️ Configuration

### Change Port
Edit `docker-compose.yml`:
```yaml
ports:
  - "YOUR_PORT:5000"
```

### File Requirements
- Format: `.xlsx` only
- Naming: `SR*-FSR_form.xlsx`
- Examples:
  - ✅ `SR12345678-FSR_form.xlsx`
  - ✅ `SR99882136-FSR_form.xlsx`
  - ❌ `firewall_rules.xlsx`
  - ❌ `SR12345678.xlsx`

## 🐛 Troubleshooting

### Upload fails
- Check filename format
- Verify file is `.xlsx`
- Ensure file doesn't already exist

### Files not showing
```bash
# Verify in container
docker exec firewall_dashboard ls -la /app/sample_requests/

# Force refresh
# Click "Refresh Data" in web UI
```

### Docker won't start
```bash
# Check logs
docker compose logs

# Rebuild
docker compose down
docker compose build --no-cache
docker compose up -d
```

### Port conflict
```bash
# Find process using port
lsof -i :5001

# Kill process
kill -9 <PID>

# Or change port in docker-compose.yml
```

## 📁 Directory Structure

```
firewall_dashboard/
├── app.py                      # Main application
├── static/
│   └── index.html             # Web interface
├── sample_requests/           # Uploaded files
├── .firewall_state.json       # Confirmed records
├── .pending_records.json      # Pending records
├── docker-compose.yml         # Docker config
├── Dockerfile                 # Container image
└── MIGRATION_GUIDE.md         # Full documentation
```

## 🔒 Security

- Container runs as non-root user
- File upload validation
- Only accept trusted files
- Consider authentication for production

## 📞 Support

### Documentation
- `MIGRATION_GUIDE.md` - Complete guide
- `DOCKER_DEPLOYMENT.md` - Docker specifics
- `QUICK_REFERENCE.md` - This file

### Debugging
```bash
# Application logs
docker compose logs -f

# System status
docker system df

# Network check
curl http://localhost:8080/api/stats
```

## 🎯 Key URLs

- Dashboard: http://localhost:8080 (Docker) or 5001 (local)
- API Stats: http://localhost:8080/api/stats
- API Files: http://localhost:8080/api/files
- API Records: http://localhost:8080/api/records
- API Upload: POST to http://localhost:8080/api/upload
