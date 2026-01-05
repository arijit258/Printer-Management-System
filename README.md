# Printer Management System

A comprehensive Django-based web application for managing print servers, monitoring print jobs, analyzing incidents, and predicting toner requirements. This system provides real-time logging, incident reporting with Root Cause Analysis (RCA), and intelligent analytics for enterprise print environments.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [Project Structure](#project-structure)
- [API Endpoints](#api-endpoints)
- [Scheduled Tasks](#scheduled-tasks)
- [Usage Guide](#usage-guide)
- [Incident Management](#incident-management)
- [Reporting](#reporting)
- [Security](#security)
- [Troubleshooting](#troubleshooting)

## Overview

The Printer Management System is designed to centralize print server management across enterprise environments. It collects print job logs from Windows print servers, provides detailed analytics on printing patterns, tracks printer incidents with automated root cause analysis, and offers predictive insights for toner replacement. The system integrates seamlessly with Active Directory for user management and provides both web-based dashboards and exportable reports.

This solution addresses common challenges in print management including troubleshooting printer failures, identifying high-volume users and printers, maintaining optimal printer performance, and proactively managing consumable supplies. By consolidating print-related data into a single platform, administrators gain visibility into printing behavior across the organization and can make data-driven decisions about printer fleet management.

## Features

### Real-Time Log Collection

The system automatically collects print job logs from configured Windows print servers at regular intervals. Each log entry captures comprehensive information including the user who initiated the print job, the document name, the target printer, number of pages, job size, client computer, and precise timestamps. This data forms the foundation for all analytics and reporting features. The collection mechanism uses Windows Event Log API integration through a Flask service, ensuring reliable data retrieval even in high-volume environments. Logs are deduplicated based on server, timestamp, job ID, and printer combination to prevent duplicate entries.

### Incident Reporting and Root Cause Analysis

Printer incidents are automatically detected and analyzed to provide actionable insights. The system monitors for common print failure patterns such as driver issues, rendering/spool problems, job cancellations, spooler warnings, and printer configuration changes. Each incident is classified with a severity level (low, medium, high, or critical) based on the frequency and type of errors detected. The Root Cause Analysis module generates structured reports identifying likely causes of incidents and provides specific recommendations for resolution. Additionally, the system predicts the probability of future failures within a 72-hour window, enabling proactive maintenance.

### Usage Analytics and Visualization

Comprehensive analytics dashboards provide insights into printing patterns across users, printers, and time periods. Administrators can view top users by page count, identify underutilized or overburdened printers, track printing trends over daily or monthly periods, and analyze printer utilization rates. Interactive charts built with Plotly and Matplotlib visualize data distributions, making it easy to identify outliers and trends. The analytics engine supports filtering by date range, specific print servers, and custom time periods for targeted analysis.

### PDF and CSV Reporting

The system generates professional PDF reports for both general usage statistics and specific user activity. Reports include summary tables, pie charts showing distributions, trend lines for temporal analysis, and executive summaries suitable for management review. All data tables can also be exported to CSV format for further analysis in spreadsheet applications. Reports are generated on-demand through the web interface and include dynamic charts created programmatically using Matplotlib.

### AD User Integration

Integration with Active Directory allows automatic mapping of usernames to full user names. Administrators can import user data from Excel files, manually add users, and search the user directory. This feature enhances reports by displaying recognizable names instead of network IDs, improving usability for non-technical stakeholders.

### Toner Prediction

The system includes predictive capabilities for estimating toner consumption based on historical printing patterns. By analyzing page counts, color versus monochrome usage, and printer-specific consumption rates, the application can forecast when toner replacements will be needed. This enables proactive ordering of supplies and reduces printer downtime due to depleted consumables.

### Multi-Server Support

The architecture supports multiple print servers simultaneously, allowing centralized management of distributed printing infrastructure. Each server can be enabled or disabled independently, and analytics can be filtered to show data from specific servers or aggregated across all configured servers.

## Architecture

### System Components

The Printer Management System consists of two primary components that work together to provide comprehensive print management capabilities:

**Django Web Application (Client)**: The main web interface handles data presentation, user authentication, analytics visualization, and report generation. Built on Django 5.2, it provides a secure, role-based interface for all system functions. The application uses MySQL for persistent storage and implements caching, pagination, and efficient query patterns to handle large datasets.

**Flask Log Service (Server)**: A lightweight Flask application runs on each Windows print server to expose Windows Event Log data through a REST API. This service queries the Windows Event Viewer for print-related events (specifically Event ID 307 and 805 for successful and failed print jobs) and returns structured JSON data. The service handles authentication and supports both HTTP and HTTPS connections with optional TLS verification.

### Data Flow

The data collection pipeline operates on a scheduled basis to ensure continuous log retrieval. The APScheduler triggers the import process every 10 minutes, calling the Django management command which connects to each configured print server's Flask API. Retrieved logs are parsed, validated, and stored in the MySQL database. Duplicate detection prevents re-importing already captured data, while the ImportStatus model tracks the success and timing of each import operation for monitoring purposes.

Once stored, the data flows through the analytics engine where aggregations, calculations, and statistical analyses prepare information for presentation. The views layer handles user requests, applying appropriate filters based on user input and returning rendered HTML pages or JSON responses for API calls. Charts and reports are generated dynamically based on the selected parameters.

### Database Schema

The MySQL database contains several interconnected models that capture different aspects of print management. The PrintServer model stores configuration for each print server including hostname, plant location, and enabled status. The PrintJob model captures individual print job records with foreign key relationships to print servers. The PrintIncidentEvent model stores Windows event data for failed or warning print events, while IncidentRCASummary contains analyzed results with severity classifications and recommendations. The ADUser model provides a local cache of Active Directory user information for enhanced reporting.

## Prerequisites

### Software Requirements

The system requires Python 3.8 or higher for the Django application and a MySQL 5.7 or higher database server. The Flask log service requires Windows Server 2016 or higher with Python 3.8+ installed. For production deployments, a web server such as Gunicorn or uWSGI is recommended, along with a reverse proxy like Nginx for handling SSL termination and static file serving.

### Network Requirements

Network connectivity is required between the Django application server and each print server on the configured API port (default 9443). The print servers must be reachable by hostname or IP address, and any intervening firewalls must allow traffic on the API port. For secure deployments, SSL certificates should be obtained and configured for both the Django application and the Flask log services.

### Windows Event Log Prerequisites

On each print server, the Windows Print Service must be configured to log events to the Application log. Event IDs 307 (successful print job) and 805 (failed print job) are typically enabled by default, but verification may be required in environments with customized logging policies.

## Installation

### Database Setup

Begin by creating the MySQL database and user account that the application will use. Connect to your MySQL server with administrative privileges and execute the following commands to create a dedicated database and user with appropriate permissions. Replace the password with a secure password that meets your organization's password policy requirements.

```sql
CREATE DATABASE printer_mgmt CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'printer_app'@'localhost' IDENTIFIED BY 'your_secure_password_here';
GRANT ALL PRIVILEGES ON printer_mgmt.* TO 'printer_app'@'localhost';
FLUSH PRIVILEGES;
```

If the Django application will connect from a remote server, replace 'localhost' with the appropriate hostname or IP address, and ensure the MySQL server's bind-address configuration allows remote connections.

### Django Application Setup

Extract the application files to your desired location, then create and activate a virtual environment to isolate dependencies. Navigate to the Client directory containing the Django project and install the required Python packages using pip. The requirements.txt file includes all necessary dependencies including Django, database drivers, scheduling libraries, and visualization tools.

```bash
cd /path/to/Printer\ Management\ System/Client
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

After installing dependencies, run Django migrations to create the database tables. The migrate command will create all necessary tables based on the models defined in the application.

```bash
python manage.py migrate
```

Create a Django superuser account to access the administration interface and all protected features of the application.

```bash
python manage.py createsuperuser
```

Collect static files to ensure CSS, JavaScript, and other static assets are properly served in production deployments.

```bash
python manage.py collectstatic
```

### Flask Log Service Setup

On each Windows print server, extract the Server component files to an appropriate directory such as C:\PrinterLogService. Create a Python virtual environment and install the required packages.

```bash
cd C:\PrinterLogService
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Configure the service by editing the config.yaml file with appropriate settings including the listening port, SSL certificate paths if HTTPS is required, and any authentication credentials. The service uses a simple token-based authentication mechanism that must match the configuration in the Django settings.

Install the Flask service as a Windows service for automatic startup using the provided installation script or by manually creating a service entry with sc.exe. Test the service installation and verify it starts successfully through the Services management console.

## Configuration

### Django Settings

The Django application's primary configuration file is located at printer_mgmt/settings.py. Key settings that may require customization include the allowed hosts list, database connection parameters, and API integration settings. The ALLOWED_HOSTS setting should include all hostnames and IP addresses from which the application will be accessed, including any load balancer or reverse proxy addresses.

Database configuration uses dictionary format under the DATABASES setting. Update the NAME, USER, PASSWORD, HOST, and PORT values to match your MySQL server configuration. For production environments, consider using environment variables or a secrets management solution to avoid storing credentials in version control.

The incident API settings control how the application connects to print server log services. INCIDENT_LOG_API_SCHEME specifies http or https, INCIDENT_LOG_API_PORT sets the listening port, INCIDENT_LOG_API_PATH defines the API endpoint path, and INCIDENT_LOG_API_VERIFY_TLS controls SSL certificate verification. The INCIDENT_LOW_SUCCESS_THRESHOLD defines the percentage below which printers are flagged as having problems in the incident dashboard.

### Print Server Configuration

Each print server must be added to the system through the Django admin interface or programmatically. Navigate to the admin section at /admin, log in with superuser credentials, and add PrintServer entries for each server. Each record requires a unique name for identification, the hostname or IP address of the server, and an optional plant or location identifier for organizational purposes.

### Authentication Settings

The application uses Django's built-in authentication system with session-based login. The LOGIN_URL, LOGIN_REDIRECT_URL, and LOGOUT_REDIRECT_URL settings control the authentication flow. For enterprise deployments, consider integrating with LDAP or Active Directory using the django-auth-ldap package for single sign-on authentication.

Security-related settings include SECURE_SSL_REDIRECT to force HTTPS, SESSION_COOKIE_SECURE to ensure cookies are only transmitted over encrypted connections, and CSRF_COOKIE_SECURE to protect against cross-site request forgery attacks. These settings should be enabled in production environments.

## Running the Application

### Development Mode

For development and testing, run the Django development server which provides automatic reloading and detailed error pages. The server will start on port 8000 by default and can be accessed from a web browser at http://localhost:8000.

```bash
python manage.py runserver 0.0.0.0:8000
```

### Production Deployment

For production deployments, use a WSGI application server such as Gunicorn, which provides better performance, process management, and logging capabilities. Install Gunicorn within your virtual environment and start the application with appropriate worker processes.

```bash
gunicorn --workers 4 --bind 0.0.0.0:8000 printer_mgmt.wsgi:application
```

Configure a reverse proxy such as Nginx to handle SSL termination, static file serving, and request routing. The proxy configuration should forward requests to the Gunicorn socket or TCP port, serve static files from the collectedstatic directory, and implement appropriate timeout and buffering settings for long-running report generation requests.

### Starting the Log Scheduler

The log import scheduler must be running to collect print job data from servers. This is typically run as a separate process from the web application. Start the scheduler using the Django management command, which will execute the import process every 10 minutes.

```bash
python manage.py run_log_scheduler
```

For production deployments, consider using a process supervisor such as systemd on Linux or the Windows Service Manager to ensure the scheduler runs continuously and restarts automatically after system reboots.

### Starting the Flask Log Service

On each print server, start the Flask log service to begin exposing event log data. For testing, run the service directly from the command line. For production, use the installed Windows service.

```bash
# Development mode
python app.py

# Production (via Windows Service)
net start PrinterLogService
```

Verify the service is running by accessing the health endpoint from a browser or using curl, which should return a JSON response indicating the service status.

## Project Structure

```
Printer Management System/
├── Client/                           # Django web application
│   ├── manage.py                     # Django management script
│   ├── requirements.txt              # Python dependencies
│   ├── printer_mgmt/                 # Django project settings
│   │   ├── settings.py               # Application settings
│   │   ├── urls.py                   # URL routing configuration
│   │   └── wsgi.py                   # WSGI application entry point
│   ├── logs/                         # Main application module
│   │   ├── models.py                 # Database models
│   │   ├── views.py                  # Request handlers and business logic
│   │   ├── urls.py                   # Application URL routing
│   │   ├── forms.py                  # Form definitions
│   │   ├── admin.py                  # Admin interface configuration
│   │   ├── utils/
│   │   │   └── incident_rca.py       # Root Cause Analysis utilities
│   │   ├── management/commands/
│   │   │   ├── import_print_logs.py  # Log import command
│   │   │   └── run_log_scheduler.py  # Scheduler command
│   │   ├── migrations/               # Database migration files
│   │   ├── templates/                # HTML templates
│   │   │   ├── logs/                 # Application templates
│   │   │   └── registration/         # Authentication templates
│   │   ├── static/                   # Static assets (CSS, JS, images)
│   │   └── tests.py                  # Unit tests
│   └── static/                       # Collected static files
└── Server/                           # Flask log service
    ├── app.py                        # Flask application
    ├── config.yaml                   # Service configuration
    ├── requirements.txt              # Service dependencies
    └── cert/                         # SSL certificates (if used)
```

## API Endpoints

### Dashboard and Analytics

The application provides a comprehensive set of web endpoints for accessing print management features. All endpoints require authentication except the login page.

The overview dashboard at /dashboard/ displays key performance indicators including total jobs, total pages printed, unique users, and printer count. Charts show the top 10 users by pages, top 10 printers by pages, and daily printing trends. Filters allow narrowing the view by print server and date range.

User analytics at /analytics/users/ lists all users with their printing statistics including total jobs, total pages, and total data volume. Each row includes links to detailed user reports and CSV export functionality. Pagination divides results across multiple pages for environments with many users.

Printer analytics at /analytics/printers/ provides similar functionality for printers, showing usage statistics and providing links to printer-specific dashboards. A special feature allows triggering incident analysis for any printer from this page.

The trends view at /trends/ provides temporal analysis with options to group data by day or month. Users can filter by specific usernames to see individual printing patterns over time.

### Jobs and Export

The jobs list view at /jobs/ provides a searchable, paginated list of all print jobs with detailed information for each entry. Filters allow narrowing by date range and print server. Export functionality generates CSV files containing all matching job records.

CSV export endpoints are available for various data types. The /jobs/export/csv/ endpoint exports all print jobs matching current filters. The /analytics/users/export/csv/ endpoint generates a user distribution report, while /analytics/printers/export/csv/ creates a printer distribution report. The /trends/export/csv/ endpoint exports trend data, and the /usage/export/datewise/csv/ endpoint provides detailed job-level exports.

### Incident Management

The incident dashboard for a specific printer is accessible at /incidents/printername/. This page displays incident statistics, event distribution charts, daily trends, and Root Cause Analysis summaries. The refresh button at /incidents/printername/refresh/ triggers a fresh fetch of incident data from the print server. PDF reports can be generated at /incidents/printername/pdf/ for offline distribution.

### User Management

The AD user management interface at /ad-users/ provides capabilities for managing the local user directory. Staff users can add new users manually, upload Excel files containing user data, search existing users, and delete outdated records. The Excel upload expects columns named "Name" and "User" containing the full name and username respectively.

### Reports

Usage reports can be generated at /reports/usage/ with options to select date ranges, print servers, and the number of top users to include. The system generates PDF reports with summary statistics, charts, and detailed tables. User-specific reports at /reports/user/ provide similar functionality for individual user analysis.

### Health Monitoring

The health check endpoint at /health/ provides system status information including the last successful import time, total jobs in the database, and any recent errors. This endpoint supports both HTML and JSON responses, making it suitable for monitoring integrations.

## Scheduled Tasks

### Log Import Schedule

The APScheduler runs the log import job every 10 minutes by default, as configured in the run_log_scheduler management command. This interval balances data freshness with system resource usage. Each import run processes up to 100,000 events per server (configurable via the max_events parameter) and updates the ImportStatus record with success or error information.

The scheduler can be customized by modifying the trigger parameters in the run_log_scheduler.py file. For higher-frequency logging environments, the interval can be reduced to 5 minutes or less. For environments with limited change rates, increasing to 15 or 30 minutes may be appropriate.

### Manual Import

For initial data population or troubleshooting, the import can be run manually using the Django management command. This is useful when setting up new print servers or when investigating data collection issues.

```bash
python manage.py import_print_logs --max-events=100000
```

The command supports optional server filtering to import logs from specific servers only, which is helpful during initial setup or when troubleshooting individual server connections.

## Usage Guide

### Initial Setup

After installation, complete the following steps to begin using the system. First, access the Django admin interface at /admin and create PrintServer entries for each print server in your environment. Configure the hostname or IP address exactly as it will be referenced in API calls, including any domain suffixes if required for DNS resolution.

Next, import Active Directory user data to enhance reports with recognizable names. Navigate to /ad-users/, click the upload form, and select an Excel file with "Name" and "User" columns. Alternatively, add users individually using the add form.

Start the log scheduler process to begin collecting historical data. The initial import may take some time depending on the volume of historical print events. Monitor the import status at /health/ to track progress. Once data collection is underway, explore the dashboards to familiarize yourself with the available analytics.

### Daily Operations

The primary workflow involves monitoring the dashboard for anomalies and investigating specific issues through drill-down capabilities. Begin each day by reviewing the overview dashboard to identify any printers with high incident rates or users with unusual printing patterns. Click through to printer-specific dashboards for detailed incident analysis when issues are detected.

For routine reporting, use the export functionality to generate CSV files for further analysis in spreadsheet applications. Generate PDF reports for management distribution on a weekly or monthly basis. The report generation interface allows customizing date ranges and selecting specific servers or users to include.

### Incident Response

When printer issues are reported, navigate to the printer's incident dashboard to review recent events and Root Cause Analysis. The severity indicator provides immediate context for the issue scope. Review the recommended actions and evidence sections to understand potential causes. Use the refresh button to fetch the latest incident data if the issue is ongoing.

For high-severity incidents, generate a PDF report using the incident report link for distribution to IT support teams or vendors. Track incident resolution by periodically refreshing the dashboard and comparing success rates over time.

## Incident Management

### Incident Detection

The system monitors print server events for indicators of printing problems. Events are categorized by Event ID with specific meanings: 842 indicates driver issues, 805 indicates render or spool problems, 808 indicates job deletion or cancellation, 372 indicates spooler warnings, and 300/306 indicate printer configuration changes. The RCA engine analyzes event patterns to identify the most likely cause of observed problems.

### Severity Classification

Incidents are classified into four severity levels based on event frequency and type. Critical severity is assigned when multiple driver (842) or render (805) failures are detected, indicating systemic problems requiring immediate attention. High severity indicates multiple driver or render issues, or several spooler warnings. Medium severity applies when total incident counts reach six or more, or when four or more job cancellations occur. Low severity is assigned for isolated incidents that may not require immediate action.

### Root Cause Analysis

The RCA engine analyzes event patterns to generate actionable insights. For each printer, it identifies the most frequent incident types, calculates confidence scores based on event frequency, and provides specific recommendations. Driver-related incidents trigger recommendations to update or rollback drivers, check print processor settings, and reinstall driver packages. Render/spool issues prompt checks on disk space, DPI settings, and spooler service status. Connectivity warnings trigger port and permissions verification.

### Failure Prediction

A predictive algorithm estimates the probability of future failures within 72 hours based on recent incident density, the presence of specific event types (driver issues weighted most heavily), job cancellation rates, and incident burst patterns. This prediction enables proactive maintenance by alerting administrators to printers likely to experience issues.

## Reporting

### Report Types

The system generates two primary report types. Usage reports provide organization-wide statistics including top users by pages printed, printer utilization rankings, and daily printing trends. These reports are useful for chargeback analysis, capacity planning, and identifying optimization opportunities. User reports focus on individual printing patterns, including job history, printer preferences, and temporal distribution of printing activity.

### PDF Report Contents

PDF reports include a header with organization branding and report metadata, executive summary tables with key metrics, pie charts showing distribution of printing activity, line charts depicting trends over time, detailed data tables with sortable columns, and footer information including page numbers and generation timestamps.

### CSV Export

CSV exports provide raw data suitable for additional analysis in spreadsheet applications or for importing into other systems. Exports include all matching records with consistent column formatting and appropriate header rows. Date filtering applied in the web interface carries through to CSV exports.

## Security

### Authentication

The application uses Django's built-in session-based authentication. Users must authenticate before accessing any functionality except the login page. Password validation enforces minimum length requirements and prevents use of common passwords. Session cookies are secured with the SECURE cookie settings when SSL is enabled.

### Authorization

Permission management follows Django's standard permission system. The superuser role has full access to all functionality including the admin interface and user management. Staff users can access the AD user management features. Regular authenticated users can view dashboards and generate reports for their own activity if user-specific filtering is enabled.

### Network Security

The Flask log service supports HTTPS with optional certificate verification. Configure SSL certificates in the service configuration and enable certificate verification in Django settings for production deployments. Consider placing the Flask service behind a VPN or restricting access via firewall rules to only allow connections from the Django application server.

### Data Protection

Sensitive data including database credentials should not be stored in version control. Use environment variables or configuration management tools to inject secrets at runtime. The application logs may contain sensitive information; configure appropriate log filtering and retention policies to meet your organization's data protection requirements.

## Troubleshooting

### Connection Issues

If the log import fails with connection errors, verify network connectivity between the Django server and print servers using ping and telnet tests. Confirm the Flask log service is running on each print server and listening on the expected port. Check firewall rules on both the Django server and print servers to ensure the API port is allowed. For HTTPS connections, verify certificate validity and that INCIDENT_LOG_API_VERIFY_TLS matches your certificate configuration.

### Import Failures

Import failures may indicate problems with the data format returned from print servers. Review the last_error field in the ImportStatus model through the health endpoint or admin interface. Common issues include malformed JSON responses, unexpected event structures, or database constraint violations. The import command includes error handling that prevents partial imports from corrupting data, but manual intervention may be required to resolve underlying data issues.

### Performance Issues

For large datasets, ensure database indexes are being used effectively by reviewing slow query logs. Consider adding database query optimization such as selecting only required fields and using select_related for foreign key access. For report generation, which can be resource-intensive, implement caching for frequently accessed data and consider generating reports asynchronously for large date ranges.

### Chart Rendering

If charts fail to render, verify that the required visualization libraries (Matplotlib, Plotly) are installed and that theAgg backend is configured for matplotlib in non-interactive environments. Check file permissions on any temporary directories used for chart generation. Review web server error logs for specific error messages that may indicate missing dependencies or configuration issues.
