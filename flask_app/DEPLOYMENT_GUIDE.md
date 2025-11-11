# Teleperformance Scheduling Optimization - Deployment Guide

This guide provides comprehensive instructions for deploying the Flask web application in different environments.

## Quick Start

### Development Environment
1. **Navigate to the flask_app directory:**
   ```bash
   cd flask_app
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start the application:**
   - **Windows:** Double-click `start_app.bat`
   - **Command Line:** `python run_app.py`

4. **Access the application:**
   - Open browser to: `http://127.0.0.1:5000`

## Production Deployment

### Prerequisites
- Python 3.8+
- Virtual environment (recommended)
- Web server (Nginx/Apache)
- WSGI server (Gunicorn/uWSGI)

### Step 1: Environment Setup
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install production WSGI server
pip install gunicorn
```

### Step 2: Configuration
Create a production configuration file `config.py`:
```python
import os

class ProductionConfig:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    UPLOAD_FOLDER = '/var/www/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    
    # Database configuration (if needed)
    # DATABASE_URL = os.environ.get('DATABASE_URL')
    
    # Security settings
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
```

### Step 3: WSGI Configuration
Create `wsgi.py`:
```python
from app import app

if __name__ == "__main__":
    app.run()
```

### Step 4: Gunicorn Configuration
Create `gunicorn.conf.py`:
```python
bind = "127.0.0.1:8000"
workers = 4
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2
max_requests = 1000
max_requests_jitter = 100
preload_app = True
```

### Step 5: Systemd Service (Linux)
Create `/etc/systemd/system/tp-scheduling.service`:
```ini
[Unit]
Description=Teleperformance Scheduling Optimization
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/tp-scheduling/flask_app
Environment="PATH=/var/www/tp-scheduling/venv/bin"
ExecStart=/var/www/tp-scheduling/venv/bin/gunicorn --config gunicorn.conf.py wsgi:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl enable tp-scheduling
sudo systemctl start tp-scheduling
sudo systemctl status tp-scheduling
```

### Step 6: Nginx Configuration
Create `/etc/nginx/sites-available/tp-scheduling`:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static {
        alias /var/www/tp-scheduling/flask_app/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    location /uploads {
        alias /var/www/uploads;
        internal;
    }

    client_max_body_size 16M;
}
```

Enable the site:
```bash
sudo ln -s /etc/nginx/sites-available/tp-scheduling /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p uploads results

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "wsgi:app"]
```

### Docker Compose
```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./uploads:/app/uploads
      - ./results:/app/results
    environment:
      - FLASK_ENV=production
      - SECRET_KEY=your-secret-key-here
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - web
    restart: unless-stopped
```

Build and run:
```bash
docker-compose up -d
```

## Security Considerations

### 1. Environment Variables
Set these environment variables in production:
```bash
export SECRET_KEY="your-very-secret-key-here"
export FLASK_ENV="production"
export UPLOAD_FOLDER="/secure/upload/path"
```

### 2. File Upload Security
- Validate file types and sizes
- Scan uploaded files for malware
- Store uploads outside web root
- Use secure file naming

### 3. HTTPS Configuration
```nginx
server {
    listen 443 ssl http2;
    ssl_certificate /path/to/certificate.crt;
    ssl_certificate_key /path/to/private.key;
    
    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    ssl_prefer_server_ciphers off;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=63072000" always;
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
}
```

### 4. Application Security
- Enable CSRF protection
- Implement rate limiting
- Add input validation
- Use secure session configuration

## Monitoring and Logging

### 1. Application Logging
Add to `app.py`:
```python
import logging
from logging.handlers import RotatingFileHandler

if not app.debug:
    file_handler = RotatingFileHandler('logs/tp-scheduling.log', maxBytes=10240, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
```

### 2. System Monitoring
Monitor these metrics:
- CPU and memory usage
- Disk space (especially uploads directory)
- Response times
- Error rates
- Active sessions

### 3. Health Check Endpoint
Add to `app.py`:
```python
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })
```

## Backup and Recovery

### 1. Data Backup
- Configuration files
- Uploaded data files
- Simulation results
- Application logs

### 2. Backup Script
```bash
#!/bin/bash
BACKUP_DIR="/backup/tp-scheduling/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Backup uploads
cp -r /var/www/uploads "$BACKUP_DIR/"

# Backup configuration
cp -r /var/www/tp-scheduling/flask_app/config "$BACKUP_DIR/"

# Backup results
cp -r /var/www/tp-scheduling/rebuild_src/outputs "$BACKUP_DIR/"

# Create archive
tar -czf "$BACKUP_DIR.tar.gz" -C /backup/tp-scheduling "$(basename $BACKUP_DIR)"
rm -rf "$BACKUP_DIR"
```

## Troubleshooting

### Common Issues

1. **Port Already in Use**
   ```bash
   # Find process using port
   lsof -i :5000
   # Kill process
   kill -9 <PID>
   ```

2. **Permission Errors**
   ```bash
   # Fix upload directory permissions
   sudo chown -R www-data:www-data /var/www/uploads
   sudo chmod -R 755 /var/www/uploads
   ```

3. **Module Import Errors**
   ```bash
   # Check Python path
   python -c "import sys; print(sys.path)"
   # Install missing dependencies
   pip install -r requirements.txt
   ```

4. **Memory Issues**
   - Increase Gunicorn worker memory limits
   - Monitor memory usage during large file uploads
   - Implement file streaming for large files

### Log Locations
- Application logs: `/var/log/tp-scheduling/`
- Nginx logs: `/var/log/nginx/`
- System logs: `/var/log/syslog`

## Performance Optimization

### 1. Caching
- Implement Redis for session storage
- Cache configuration data
- Use CDN for static assets

### 2. Database Optimization
- Add database connection pooling
- Implement query optimization
- Use database indexing

### 3. File Handling
- Implement chunked file uploads
- Use background tasks for large processing
- Compress static assets

## Maintenance

### Regular Tasks
- Update dependencies
- Rotate logs
- Clean old uploads
- Monitor disk space
- Review security logs

### Update Procedure
1. Backup current installation
2. Test updates in staging environment
3. Deploy during maintenance window
4. Verify functionality
5. Monitor for issues

---

**Support Contact:**
- Technical Support: support@teleperformance.com
- Emergency Contact: +1-XXX-XXX-XXXX
- Documentation: Internal Wiki

**Last Updated:** January 2025