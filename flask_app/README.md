# Teleperformance Scheduling Optimization Web Application

A professional Flask-based web interface for the Teleperformance scheduling optimization system. This application transforms the command-line scheduling system into a comprehensive enterprise-grade web platform suitable for BPO operations.

## Features

### 🎯 Core Functionality
- **File Upload Interface**: Drag-and-drop CSV file upload with validation and preview
- **Configuration Management**: Comprehensive forms for all scheduling parameters and restrictions
- **Simulation Execution**: Real-time progress tracking and results handling
- **Results Visualization**: Interactive charts, metrics, and downloadable reports
- **Professional UI**: Teleperformance-branded interface with responsive design

### 📊 Dashboard Features
- System status monitoring
- Configuration summary display
- Recent simulations history
- Quick action buttons
- Real-time metrics

### 🔧 Technical Features
- Integration with existing scheduling services
- Session-based state management
- RESTful API endpoints
- File upload security and validation
- Professional error handling
- Bootstrap 5 responsive design

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- Modern web browser (Chrome, Firefox, Safari, Edge)

## Installation

### Option 1: Quick Start (Windows)
1. Navigate to the `flask_app` directory
2. Double-click `start_app.bat`
3. The script will automatically install dependencies and start the server

### Option 2: Manual Installation
1. **Clone or navigate to the project directory:**
   ```bash
   cd flask_app
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create uploads directory:**
   ```bash
   mkdir uploads
   ```

4. **Start the application:**
   ```bash
   python run_app.py
   ```

### Option 3: Development Mode
```bash
# Set environment variables
set FLASK_ENV=development  # Windows
export FLASK_ENV=development  # Linux/Mac

# Start with debug mode
python run_app.py --debug
```

## Usage

### 1. Starting the Application
- **Windows**: Double-click `start_app.bat`
- **Command Line**: Run `python run_app.py`
- **Development**: Run with `--debug` flag for auto-reload

### 2. Accessing the Web Interface
1. Open your web browser
2. Navigate to: `http://127.0.0.1:5000`
3. You'll see the Teleperformance dashboard

### 3. Basic Workflow

#### Step 1: Upload Data
1. Click "Upload Files" from the dashboard
2. Drag and drop your IDP forecast CSV file
3. Review the data preview
4. Confirm the upload

#### Step 2: Configure Parameters
1. Navigate to "Configuration"
2. Set scheduling parameters:
   - Shift patterns and timing
   - Staffing requirements
   - Break schedules
   - Overtime policies
   - Performance targets
3. Save your configuration profile

#### Step 3: Run Simulation
1. Go to "Run Simulation"
2. Review pre-flight checks
3. Select configuration profile
4. Start the simulation
5. Monitor progress in real-time

#### Step 4: View Results
1. Navigate to "Results"
2. Review key metrics and KPIs
3. Analyze interactive charts
4. Download detailed reports
5. Export schedules for implementation

## File Structure

```
flask_app/
├── app.py                 # Main Flask application
├── run_app.py            # Startup script
├── start_app.bat         # Windows startup batch file
├── requirements.txt      # Python dependencies
├── README.md            # This file
├── templates/           # HTML templates
│   ├── base.html        # Base template with branding
│   ├── dashboard.html   # Main dashboard
│   ├── upload.html      # File upload interface
│   ├── configuration.html # Configuration management
│   ├── run_simulation.html # Simulation execution
│   ├── results.html     # Results visualization
│   └── error.html       # Error handling
├── static/              # Static assets (auto-created)
│   ├── css/            # Custom stylesheets
│   ├── js/             # Custom JavaScript
│   └── images/         # Images and icons
└── uploads/             # File upload directory (auto-created)
```

## Configuration

### Environment Variables
- `FLASK_ENV`: Set to `development` for debug mode
- `FLASK_HOST`: Server host (default: 127.0.0.1)
- `FLASK_PORT`: Server port (default: 5000)
- `FLASK_DEBUG`: Enable debug mode (0 or 1)

### Application Settings
The application can be configured through:
- Environment variables
- Configuration files
- Web interface settings

## Integration

### Existing System Integration
The Flask application integrates with existing scheduling system components:
- `simulation_service.py`: Core simulation engine
- `config_service.py`: Configuration management
- `data_processor.py`: Data processing utilities
- Existing Pydantic models and JSON configurations

### API Endpoints
- `GET /`: Dashboard
- `GET /upload`: File upload interface
- `POST /api/upload`: File upload handler
- `GET /configuration`: Configuration management
- `POST /api/configuration`: Save configuration
- `GET /run_simulation`: Simulation interface
- `POST /api/run_simulation`: Start simulation
- `GET /results`: Results visualization
- `GET /api/results/<id>`: Get simulation results

## Troubleshooting

### Common Issues

1. **Port Already in Use**
   ```
   Error: [Errno 10048] Only one usage of each socket address
   ```
   - Solution: Change port in environment variable or kill existing process

2. **Module Not Found**
   ```
   ModuleNotFoundError: No module named 'flask'
   ```
   - Solution: Install dependencies with `pip install -r requirements.txt`

3. **File Upload Errors**
   - Check file format (CSV required)
   - Verify file size (max 16MB)
   - Ensure uploads directory exists

4. **Configuration Errors**
   - Verify JSON format in configuration files
   - Check required fields are populated
   - Validate date/time formats

### Debug Mode
Enable debug mode for detailed error messages:
```bash
python run_app.py --debug
```

### Logs
Check console output for detailed error information and application status.

## Security Considerations

- File upload validation and size limits
- Secure filename handling
- Session management
- Input sanitization
- CSRF protection (recommended for production)

## Production Deployment

For production deployment, consider:
- Using a production WSGI server (Gunicorn, uWSGI)
- Setting up reverse proxy (Nginx, Apache)
- Configuring SSL/TLS certificates
- Setting up proper logging
- Database integration for persistent storage
- Load balancing for high availability

## Support

For technical support or questions:
- Internal IT Support: extension 1234
- Email: support@teleperformance.com
- Documentation: This README and inline help

## License

Internal Teleperformance application. All rights reserved.

---

**Teleperformance Scheduling Optimization System**  
*Empowering efficient workforce management through intelligent scheduling*