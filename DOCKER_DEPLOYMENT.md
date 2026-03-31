# Docker Deployment Guide

## Quick Start

### Option 1: Automated Deployment (Recommended)

Run the deployment script:

```bash
./deploy-to-docker.sh
```

This will:
- Build the Docker image
- Set up the data directory
- Start the container
- Make the dashboard available at http://localhost:8080

### Option 2: Manual Deployment

1. **Build the Docker image:**
   ```bash
   docker compose build
   ```

2. **Start the container:**
   ```bash
   docker compose up -d
   ```

3. **Access the dashboard:**
   Open http://localhost:8080 in your browser

## File Upload Methods

### Method 1: Web Interface (Recommended)

1. Open http://localhost:8080
2. Use the "Upload FSR File" section at the top
3. Select your `.xlsx` file (must be named `SR*-FSR_form.xlsx`)
4. Click "Upload File"
5. New records will appear in the "Pending Review" section

### Method 2: Direct File Copy

Copy files directly to the `sample_requests` directory:

```bash
# From host machine
cp SR12345678-FSR_form.xlsx ./sample_requests/

# Or from within Docker
docker cp SR12345678-FSR_form.xlsx firewall_dashboard:/app/sample_requests/
```

Then click "Refresh Data" in the web interface.

### Method 3: Docker Volume Mount

The `sample_requests` directory is mounted as a volume. Any files placed there will be automatically detected:

```bash
# Mount point on host (create if needed)
mkdir -p ./sample_requests

# Copy files
cp *.xlsx ./sample_requests/

# Refresh in web UI
```

## Managing Files

### View Uploaded Files

Scroll down to the "Uploaded Files" section in the dashboard to see:
- All uploaded files
- File sizes
- Number of records per file
- Delete button for each file

### Delete Files

**Via Web Interface:**
1. Go to "Uploaded Files" section
2. Click "Delete" next to the file you want to remove
3. Confirm deletion

**Via Command Line:**
```bash
# Remove from host
rm ./sample_requests/SR12345678-FSR_form.xlsx

# Or from Docker
docker exec firewall_dashboard rm /app/sample_requests/SR12345678-FSR_form.xlsx
```

Then click "Refresh Data" in the web interface.

## Data Persistence

Your data is persisted in Docker volumes:

- **Application state**: `.firewall_state.json` → `app_state` volume
- **Pending records**: `.pending_records.json` → `app_pending` volume
- **Uploaded files**: `sample_requests/` → Host directory mount

To backup data:
```bash
# Backup state files
docker run --rm \
  -v firewall_dashboard_app_state:/source \
  -v $(pwd):/backup \
  alpine tar czf /backup/firewall_state_backup.tar.gz -C /source .

# Backup uploaded files
tar czf firewall_files_backup.tar.gz ./sample_requests/
```

## Useful Docker Commands

```bash
# View logs
docker compose logs -f

# View specific container logs
docker logs firewall_dashboard -f

# Stop the container
docker compose down

# Restart the container
docker compose restart

# Rebuild and restart
docker compose up -d --build

# Access container shell
docker exec -it firewall_dashboard bash

# Check container status
docker compose ps

# Remove everything (including volumes)
docker compose down -v
```

## Troubleshooting

### Container won't start

Check logs:
```bash
docker compose logs
```

Common issues:
- Port 8080 already in use: Change port in `docker-compose.yml`
- Permission errors: Run `chmod -R 755 ./sample_requests`

### Files not showing up

1. Ensure files are in correct directory:
   ```bash
   docker exec firewall_dashboard ls -la /app/sample_requests/
   ```

2. Click "Refresh Data" in the web interface

3. Check file naming format (must be `SR*-FSR_form.xlsx`)

### Upload fails

- Check file format (must be `.xlsx`)
- Verify filename pattern (`SR*-FSR_form.xlsx`)
- Check disk space: `docker system df`
- Review logs: `docker compose logs`

## Configuration

### Change Port

Edit `docker-compose.yml`:
```yaml
ports:
  - "8080:5000"  # Change 8080 to desired port
```

### Add Environment Variables

Edit `docker-compose.yml`:
```yaml
environment:
  - FLASK_APP=app.py
  - FLASK_ENV=production
  - MAX_UPLOAD_SIZE=10MB  # Custom variable example
```

## Production Deployment

For production use:

1. **Use a proper web server** (nginx, traefik) as reverse proxy
2. **Set up SSL/TLS** certificates
3. **Configure proper logging**
4. **Set up monitoring** and alerts
5. **Regular backups** of volumes
6. **Resource limits** in docker-compose.yml

Example production docker-compose.yml:
```yaml
services:
  firewall-dashboard:
    build: .
    container_name: firewall_dashboard
    ports:
      - "8080:5000"
    volumes:
      - app_state:/app/.firewall_state.json
      - app_pending:/app/.pending_records.json
      - ./sample_requests:/app/sample_requests
    environment:
      - FLASK_APP=app.py
      - FLASK_ENV=production
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 512M

volumes:
  app_state:
  app_pending:
```

## Security Notes

- The container runs as non-root user `appuser`
- Only upload files from trusted sources
- Keep Docker and host system updated
- Use firewall rules to restrict access if needed
- Consider adding authentication for production use

## Support

For issues or questions:
1. Check logs: `docker compose logs -f`
2. Review this guide
3. Check application logs in container
4. Verify file permissions and formats
