print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
print("!!! EXECUTING THIS VERSION OF enhanced_dashboard_fixed.py !!!")
print(f"!!! Script path: {__file__} !!!")
print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
import sys # Ensure sys is imported if not already for the logger below
import os
import sys
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import webbrowser
from flask import Flask, render_template, request, jsonify, send_from_directory
import threading
import time
import matplotlib
matplotlib.use('Agg')
import io
import base64
from copy import deepcopy
import glob
import subprocess
import traceback
import logging
import math
import random
import csv
from collections import defaultdict
import uuid # Added for simulation IDs
import sqlite3 # Added for persistent storage
import queue # Added for DB writer queue
from simulation_runner_utils import update_config_from_params, run_optimization_core, generate_parameter_combinations # Added for simulation runs

# --- DB Write Queue ---
DB_WRITE_QUEUE = queue.Queue()
# --- Simulation Task Queue & Workers ---
SIMULATION_TASK_QUEUE = queue.Queue()
NUM_WORKERS = 4 # Number of concurrent simulation workers

# Configure logging
logging.basicConfig(
    level=logging.DEBUG, # Set root logger to DEBUG
    format='%(asctime)s - %(levelname)s - %(message)s'
)

print("Starting enhanced dashboard script...")

# Initialize Flask app
app = Flask(__name__, template_folder='.')

# Standard Flask Logging Configuration
if app.logger.handlers: # Check if default handler exists
    app.logger.removeHandler(app.logger.handlers[0]) # Remove default handler if it exists
handler = logging.StreamHandler(sys.stdout)
handler.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
app.logger.addHandler(handler)
app.logger.setLevel(logging.DEBUG)
app.logger.info("Flask logger configured for DEBUG output to stdout.")
app.logger.info("enhanced_dashboard_fixed.py script execution started/reloaded.")

app.config['TEMPLATES_AUTO_RELOAD'] = True

# --- Configuration for serving output files ---
OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outputs')
if not os.path.exists(OUTPUTS_DIR):
    os.makedirs(OUTPUTS_DIR)
    app.logger.info(f"Created outputs directory at: {OUTPUTS_DIR}")
else:
    app.logger.info(f"Outputs directory already exists at: {OUTPUTS_DIR}")

@app.route('/outputs/<path:filepath>')
def serve_output_file(filepath):
    """Serves a file from the OUTPUTS_DIR directory."""
    app.logger.info(f"Attempting to serve file: {filepath} from {OUTPUTS_DIR}")

    # Basic security: prevent access to files outside OUTPUTS_DIR
    # os.path.normpath is important to resolve '..' and other relative path components.
    # os.path.abspath ensures we are comparing absolute paths.
    requested_abs_path = os.path.normpath(os.path.join(OUTPUTS_DIR, filepath))
    outputs_abs_path = os.path.abspath(OUTPUTS_DIR)

    if not requested_abs_path.startswith(outputs_abs_path):
        app.logger.warning(f"Access denied for filepath: {filepath}. Resolved path {requested_abs_path} is outside {outputs_abs_path}")
        return "Access denied: Path traversal attempt detected.", 403

    # Check if the file exists and is a file (not a directory)
    if not os.path.exists(requested_abs_path) or not os.path.isfile(requested_abs_path):
        app.logger.warning(f"File not found: {filepath} (resolved to {requested_abs_path})")
        return "File not found", 404

    # Extract the directory part relative to OUTPUTS_DIR and the filename
    # send_from_directory expects the directory relative to the app's root or an absolute path,
    # and then the filename.
    # For send_from_directory, the first argument is the directory to serve from,
    # and the second is the path relative to that directory.
    # In our case, filepath already includes subdirectories relative to OUTPUTS_DIR.
    # So, we need to pass OUTPUTS_DIR as the directory and filepath as the path_name.
    
    # However, the example provided splits filepath into directory and filename.
    # Let's stick to the example's structure for send_from_directory usage.
    try:
        # The `directory` for send_from_directory should be the base from which files are served.
        # The `filename` (or path argument to send_from_directory) is relative to that base.
        # In this case, `filepath` is already relative to `OUTPUTS_DIR`.
        # So, `directory_to_serve_from` is `OUTPUTS_DIR` and `path_to_file_within_directory` is `filepath`.

        # Let's re-evaluate the example's use of os.path.dirname(filepath) and os.path.basename(filepath)
        # If filepath is "sim_1/report.html", then:
        # os.path.dirname(filepath) is "sim_1"
        # os.path.basename(filepath) is "report.html"
        # send_from_directory(os.path.join(OUTPUTS_DIR, "sim_1"), "report.html")
        # This seems correct.

        # The directory argument to send_from_directory should be an absolute path
        # or a path relative to the application root.
        # Using an absolute path (outputs_abs_path) is safer.
        
        # The path argument to send_from_directory should be the filename itself,
        # or a path relative to the directory specified in the first argument.

        # If filepath is "subdir1/subdir2/file.html"
        # We want to serve "file.html" from "OUTPUTS_DIR/subdir1/subdir2"
        # So, directory_for_send = os.path.join(outputs_abs_path, os.path.dirname(filepath))
        # filename_for_send = os.path.basename(filepath)

        # Ensure the path is safe and within the intended directory
        # The `filepath` itself is the path relative to `OUTPUTS_DIR`
        # `send_from_directory` handles the path joining and security for its arguments.
        # The first argument to `send_from_directory` is the directory from which to serve files.
        # The second argument is the path to the file, relative to the first argument.

        app.logger.info(f"Serving file using send_from_directory: directory='{OUTPUTS_DIR}', filename='{filepath}', as_attachment=False")
        return send_from_directory(OUTPUTS_DIR, filepath, as_attachment=False)

    except Exception as e:
        app.logger.error(f"Error serving file {filepath}: {str(e)}", exc_info=True)
        return "Error serving file", 500
# --- Database Setup ---
DATABASE_FILE = 'simulations.db'

def get_db_connection():
    """Creates a database connection."""
    conn = sqlite3.connect(DATABASE_FILE, timeout=10.0)
    conn.row_factory = sqlite3.Row # Allows accessing columns by name
    return conn

def init_db():
    """Initializes the database and creates the simulations table if it doesn't exist."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS simulations (
                id TEXT PRIMARY KEY,
                parameters TEXT,
                status TEXT,
                start_time TEXT,
                end_time TEXT,
                result_schedule_path TEXT,
                result_gap_path TEXT,
                result_metrics_path TEXT,
                result_html_path TEXT,
                error_message TEXT,
                score REAL
            )
        ''')
        conn.commit()
        app.logger.info(f"Database '{DATABASE_FILE}' initialized and 'simulations' table schema base ensured.")

        # Check if 'score' column exists and add it if not
        cursor.execute("PRAGMA table_info(simulations)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'score' not in columns:
            app.logger.info("Column 'score' not found in 'simulations' table. Adding it...")
            cursor.execute("ALTER TABLE simulations ADD COLUMN score REAL")
            conn.commit()
            app.logger.info("Column 'score' added to 'simulations' table.")
        else:
            app.logger.info("Column 'score' already exists in 'simulations' table.")

    except sqlite3.Error as e:
        app.logger.error(f"Database initialization error: {e}")
    finally:
        if conn:
            conn.close()

init_db() # Initialize DB when the app starts

def database_writer_thread_func():
    """
    Monitors the DB_WRITE_QUEUE and executes database write operations sequentially.
    """
    app.logger.info("Database writer thread started.")
    while True:
        try:
            operation_details = DB_WRITE_QUEUE.get() # Blocks until an item is available
            op_type = operation_details.get('type')
            op_data = operation_details.get('data')
            app.logger.debug(f"DBWriter: Received operation: {op_type}, Data: {op_data}")

            conn_writer = None
            try:
                conn_writer = get_db_connection()
                cursor_writer = conn_writer.cursor()

                if op_type == 'INSERT_SIMULATION':
                    # Expected data: {'id': ..., 'parameters': ..., 'status': ..., 'start_time': ...}
                    sim_id = op_data.get('id')
                    params_json = op_data.get('parameters')
                    status = op_data.get('status', 'pending')
                    start_time = op_data.get('start_time')
                    
                    cursor_writer.execute("""
                        INSERT INTO simulations (id, parameters, status, start_time)
                        VALUES (?, ?, ?, ?)
                    """, (sim_id, params_json, status, start_time))
                    app.logger.info(f"DBWriter: Executed INSERT_SIMULATION for ID: {sim_id}")

                elif op_type == 'UPDATE_STATUS':
                    # Expected data: {'sim_id': ..., 'status': ..., 'error_message': (optional), 'end_time': (optional)}
                    sim_id = op_data.get('sim_id')
                    status = op_data.get('status')
                    error_msg = op_data.get('error_message')
                    end_time = op_data.get('end_time', datetime.now().isoformat())

                    if error_msg:
                        cursor_writer.execute("UPDATE simulations SET status = ?, error_message = ?, end_time = ? WHERE id = ?",
                                              (status, error_msg, end_time, sim_id))
                    else:
                        cursor_writer.execute("UPDATE simulations SET status = ?, end_time = ? WHERE id = ?",
                                              (status, end_time, sim_id))
                    app.logger.info(f"DBWriter: Executed UPDATE_STATUS for ID: {sim_id} to {status}")

                elif op_type == 'SAVE_RESULTS':
                    # Expected data: {'sim_id': ..., 'status': ..., 'results_payload': {...}, 'score': ...}
                    # results_payload: {'schedule_path': ..., 'gap_path': ..., 'metrics_path': ..., 'html_path': ...}
                    sim_id = op_data.get('sim_id')
                    status = op_data.get('status', 'completed') # Default to completed
                    results = op_data.get('results_payload', {})
                    score = op_data.get('score')
                    end_time = datetime.now().isoformat()

                    cursor_writer.execute("""
                        UPDATE simulations
                        SET status = ?, end_time = ?, result_schedule_path = ?, result_gap_path = ?,
                            result_metrics_path = ?, result_html_path = ?, score = ?
                        WHERE id = ?
                    """, (status, end_time,
                          results.get('schedule_path'), results.get('gap_path'),
                          results.get('metrics_path'), results.get('html_path'),
                          score, sim_id))
                    app.logger.info(f"DBWriter: Executed SAVE_RESULTS for ID: {sim_id} with score {score}")
                
                elif op_type == 'BATCH_UPDATE_STATUS_TO_STOPPED':
                    # Expected data: {'sim_ids': [...], 'error_message': ..., 'end_time': ...}
                    sim_ids_to_stop = op_data.get('sim_ids', [])
                    error_message = op_data.get('error_message', "Stopped by 'Stop All' request.")
                    stop_time = op_data.get('end_time', datetime.now().isoformat())
                    
                    if sim_ids_to_stop:
                        for s_id in sim_ids_to_stop:
                            cursor_writer.execute("UPDATE simulations SET status = ?, error_message = ?, end_time = ? WHERE id = ?",
                                                  ("stopped", error_message, stop_time, s_id))
                        app.logger.info(f"DBWriter: Executed BATCH_UPDATE_STATUS_TO_STOPPED for {len(sim_ids_to_stop)} IDs.")
                    else:
                        app.logger.warning("DBWriter: BATCH_UPDATE_STATUS_TO_STOPPED received empty sim_ids list.")

                else:
                    app.logger.warning(f"DBWriter: Unknown operation type: {op_type}")

                conn_writer.commit()

            except sqlite3.Error as e_sqlite:
                app.logger.error(f"DBWriter: SQLite error during operation {op_type} for data {op_data}: {e_sqlite}", exc_info=True)
                if conn_writer:
                    conn_writer.rollback() # Rollback on error
            except Exception as e_op:
                app.logger.error(f"DBWriter: General error during operation {op_type} for data {op_data}: {e_op}", exc_info=True)
                if conn_writer: # Should always rollback on general exception too if conn exists
                    conn_writer.rollback()
            finally:
                if conn_writer:
                    conn_writer.close()
                DB_WRITE_QUEUE.task_done() # Signal that the task is done

        except queue.Empty: # Should not happen with blocking get, but good practice
            time.sleep(0.1) # Wait a bit if queue is empty (though get() blocks)
        except Exception as e_outer:
            app.logger.error(f"DBWriter: Critical error in writer thread loop: {e_outer}", exc_info=True)
            # Potentially log and continue, or decide to break if error is unrecoverable
            # For now, log and continue to try processing next item.
            # If DB_WRITE_QUEUE.get() itself fails catastrophically, the thread might die.
            # Ensure task_done is called if an item was retrieved but failed before op processing.
            # This is tricky if get() fails. If get() succeeds but op_type access fails, task_done might be missed.
            # A more robust way might be to put task_done in a finally block for the item processing.
            # The current structure has task_done within the item processing's finally.

# --- End Database Setup ---

# Define day-off patterns
# Consecutive day off patterns (7 patterns with 2 consecutive days off)
CONSECUTIVE_DAY_OFF_PATTERNS = [
    {"name": "Off Sat-Sun", "off_days": ["Saturday", "Sunday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "type": "consecutive"},
    {"name": "Off Sun-Mon", "off_days": ["Sunday", "Monday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "type": "consecutive"},
    {"name": "Off Mon-Tue", "off_days": ["Monday", "Tuesday"], "work_days": ["Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], "type": "consecutive"},
    {"name": "Off Tue-Wed", "off_days": ["Tuesday", "Wednesday"], "work_days": ["Thursday", "Friday", "Saturday", "Sunday", "Monday"], "type": "consecutive"},
    {"name": "Off Wed-Thu", "off_days": ["Wednesday", "Thursday"], "work_days": ["Friday", "Saturday", "Sunday", "Monday", "Tuesday"], "type": "consecutive"},
    {"name": "Off Thu-Fri", "off_days": ["Thursday", "Friday"], "work_days": ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday"], "type": "consecutive"},
    {"name": "Off Fri-Sat", "off_days": ["Friday", "Saturday"], "work_days": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"], "type": "consecutive"}
]

# Split day off patterns (15 split day-off patterns)
SPLIT_DAY_OFF_PATTERNS = [
    {"name": "Off Mon+Wed", "off_days": ["Monday", "Wednesday"], "work_days": ["Tuesday", "Thursday", "Friday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Thu", "off_days": ["Monday", "Thursday"], "work_days": ["Tuesday", "Wednesday", "Friday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Fri", "off_days": ["Monday", "Friday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Sat", "off_days": ["Monday", "Saturday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Sun", "off_days": ["Monday", "Sunday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Tue+Thu", "off_days": ["Tuesday", "Thursday"], "work_days": ["Monday", "Wednesday", "Friday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Tue+Fri", "off_days": ["Tuesday", "Friday"], "work_days": ["Monday", "Wednesday", "Thursday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Tue+Sat", "off_days": ["Tuesday", "Saturday"], "work_days": ["Monday", "Wednesday", "Thursday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Tue+Sun", "off_days": ["Tuesday", "Sunday"], "work_days": ["Monday", "Wednesday", "Thursday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Wed+Fri", "off_days": ["Wednesday", "Friday"], "work_days": ["Monday", "Tuesday", "Thursday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Wed+Sat", "off_days": ["Wednesday", "Saturday"], "work_days": ["Monday", "Tuesday", "Thursday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Wed+Sun", "off_days": ["Wednesday", "Sunday"], "work_days": ["Monday", "Tuesday", "Thursday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Thu+Sat", "off_days": ["Thursday", "Saturday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Thu+Sun", "off_days": ["Thursday", "Sunday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Fri+Sun", "off_days": ["Friday", "Sunday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Saturday"], "type": "split"}
]

# One weekend day off patterns (work Saturday or work Sunday, but not both)
ONE_WEEKEND_DAY_OFF_PATTERNS = [
    {"name": "Off Sat Only", "off_days": ["Saturday", "Wednesday"], "work_days": ["Sunday", "Monday", "Tuesday", "Thursday", "Friday"], "type": "one_weekend"},
    {"name": "Off Sun Only", "off_days": ["Sunday", "Wednesday"], "work_days": ["Monday", "Tuesday", "Thursday", "Friday", "Saturday"], "type": "one_weekend"}
]

# Default to consecutive day off patterns
DAY_OFF_PATTERNS = CONSECUTIVE_DAY_OFF_PATTERNS

# Helper function to create default configuration
def get_default_config():
    """Create a default configuration with reasonable values"""
    return {
        "constants": {
            "shift_length": 8.5,
            "intervals_per_day": 48
        },
        "pattern_distribution": {
            "use_dynamic_weights": True
        },
        "day_off_patterns": {
            "allow_split_day_offs": False,
            "split_day_offs_percentage": 30,
            "allow_one_weekend_day": False,
            "one_weekend_day_percentage": 40
        },
        "demand_analysis": {
            "high_demand_threshold_percentile": 75,
            "low_demand_threshold_percentile": 25
        },
        "shift_scoring": {
            "peak_coverage_max_boost": 1.5,
            "overnight_adjustment": 0.8,
            "business_hours_boost": 1.1
        },
        "team_constraints": {
            "enforce_team_start_times": True,
            "default_team_size": 12,
            "allow_partial_teams": True,
            "team_start_time_strategy": "weighted_distribution"
        },
        "optimization": {
            "iterations": 60,
            "phase1_ratio": 0.5,
            "high_demand_period_weight": 0.5,
            "low_demand_period_weight": 2.0,
            "overnight_period_weight": 2.5,
            "medium_demand_min_weight": 1.0,
            "medium_demand_max_weight": 1.5,
            "max_moves_per_iteration": 3
        }
    }

# active_simulations = {} # For storing simulation status and results - REPLACED BY SQLITE

# Global data storage
schedule_data = {
    'agent_schedules': None,
    'staffing_gaps': None,
    'forecast': None,
    'config': get_default_config(), # Initialize with default config
    'latest_results': {
        'schedule_file': None,
        'gap_file': None,
        'visualization': None,
        'metrics': None
    }
}

# Global dictionary to store stop flags for simulations
SIMULATION_STOP_FLAGS = {}
# Dictionary to keep track of active simulation threads (simulation_id: thread_object)
# This will be populated when threads are started.
active_simulation_threads = {}
# Try to load configuration from disk
try:
    if os.path.exists('scheduling_config.json'):
        with open('scheduling_config.json', 'r') as f:
            loaded_config = json.load(f)
            # Use the loaded config
            schedule_data['config'] = loaded_config
            logging.info("Loaded configuration from scheduling_config.json at startup")
    else:
        # Save default config to disk
        with open('scheduling_config.json', 'w') as f:
            json.dump(schedule_data['config'], f, indent=2)
        logging.info("Created default configuration file scheduling_config.json")
except Exception as e:
    logging.warning(f"Could not load or save configuration: {str(e)}")
    logging.info("Using in-memory default configuration")

# Flask routes
@app.route('/')
def index():
    print("Serving main dashboard page")
    return render_template('optimizer_dashboard.html')

@app.route('/api/get_files', methods=['GET'])
def get_files():
    pattern = request.args.get('pattern', '*')
    files = glob.glob(pattern)
    files.sort(key=os.path.getmtime, reverse=True)
    
    return jsonify({
        'status': 'success',
        'files': files
    })

@app.route('/api/load_data', methods=['POST'])
def load_data():
    data = request.json
    app.logger.info(f"/api/load_data called with payload: {data}")

    # Define outputs directory (already globally defined as OUTPUTS_DIR)
    # OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outputs')

    def find_latest_file_in_dir(directory, pattern):
        """Finds the most recent file in a directory matching a pattern."""
        try:
            files = glob.glob(os.path.join(directory, pattern))
            if not files:
                return None
            # Sort by modification time, most recent first
            files.sort(key=lambda f: os.path.getmtime(f), reverse=True)
            return files[0]
        except Exception as e:
            app.logger.error(f"Error finding latest file for pattern {pattern} in {directory}: {e}")
            return None

    # Find latest schedule and gap files in OUTPUTS_DIR
    latest_schedule_file_path = find_latest_file_in_dir(OUTPUTS_DIR, 'agent_schedules_perfect_*.csv')
    latest_gap_file_path = find_latest_file_in_dir(OUTPUTS_DIR, 'staffing_gap_analysis_perfect_*.csv')

    schedule_file_to_load = None
    gap_file_to_load = None

    if latest_schedule_file_path:
        schedule_file_to_load = latest_schedule_file_path
        app.logger.info(f"Found latest schedule file in outputs: {schedule_file_to_load}")
    else:
        app.logger.warning(f"No 'agent_schedules_perfect_*.csv' found in {OUTPUTS_DIR}. Falling back to request or default.")
        # Fallback to request or a default if needed, or error out
        schedule_file_to_load = data.get('schedule_file') # Get from request if provided
        if not schedule_file_to_load:
             app.logger.error(f"No schedule file found in {OUTPUTS_DIR} and no schedule_file provided in request.")
             return jsonify({'status': 'error', 'message': f"No schedule file found in {OUTPUTS_DIR} or provided in request."}), 400

    if latest_gap_file_path:
        gap_file_to_load = latest_gap_file_path
        app.logger.info(f"Found latest gap file in outputs: {gap_file_to_load}")
    else:
        app.logger.warning(f"No 'staffing_gap_analysis_perfect_*.csv' found in {OUTPUTS_DIR}. Falling back to request or default.")
        gap_file_to_load = data.get('gap_file') # Get from request if provided
        if not gap_file_to_load:
            app.logger.error(f"No gap analysis file found in {OUTPUTS_DIR} and no gap_file provided in request.")
            return jsonify({'status': 'error', 'message': f"No gap analysis file found in {OUTPUTS_DIR} or provided in request."}), 400

    # Forecast file can still be loaded from its default location or as specified
    forecast_file_to_load = data.get('forecast_file', 'idp_forecast_with_day.csv')
    if not os.path.exists(forecast_file_to_load):
        # Try root if not found in current path (e.g. if relative path was given from a different context)
        if os.path.exists(os.path.basename(forecast_file_to_load)):
             forecast_file_to_load = os.path.basename(forecast_file_to_load)
        else:
            app.logger.error(f"Forecast file '{forecast_file_to_load}' not found.")
            return jsonify({'status': 'error', 'message': f"Forecast file '{forecast_file_to_load}' not found."}), 400
            
    try:
        app.logger.info(f"Attempting to load data from: Schedule='{schedule_file_to_load}', Gap='{gap_file_to_load}', Forecast='{forecast_file_to_load}'")
        
        schedule_data['agent_schedules'] = pd.read_csv(schedule_file_to_load)
        schedule_data['staffing_gaps'] = pd.read_csv(gap_file_to_load)
        schedule_data['forecast'] = pd.read_csv(forecast_file_to_load)

        # Ensure 'Day' column is present in the loaded forecast data
        if 'Day' not in schedule_data['forecast'].columns:
            app.logger.info(f"/api/load_data: 'Day' column not found in {forecast_file_to_load}. Attempting to add it.")
            try:
                from add_day_column import add_day_column # Ensure this import is at the top of the file or handled appropriately
                schedule_data['forecast'] = add_day_column(schedule_data['forecast'].copy()) # Operate on a copy and reassign
                app.logger.info(f"/api/load_data: Successfully added 'Day' column to schedule_data['forecast']. New columns: {schedule_data['forecast'].columns.tolist()}")
            except ImportError:
                app.logger.error("/api/load_data: Could not import add_day_column. 'Day' column might be missing from forecast.")
                # Potentially return error or proceed with caution
            except Exception as e_add_day:
                app.logger.error(f"/api/load_data: Error adding 'Day' column to forecast: {e_add_day}", exc_info=True)
                # Potentially return error
        else:
            app.logger.info(f"/api/load_data: 'Day' column already present in {forecast_file_to_load}. Columns: {schedule_data['forecast'].columns.tolist()}")
        
        app.logger.debug(f"Loaded schedule_df (agent_schedules) head: \n{schedule_data['agent_schedules'].head().to_string() if schedule_data['agent_schedules'] is not None else 'None'}")
        app.logger.debug(f"Loaded schedule_df (agent_schedules) shape: {schedule_data['agent_schedules'].shape if schedule_data['agent_schedules'] is not None else 'None'}")
        app.logger.debug(f"Loaded gap_df (staffing_gaps) head: \n{schedule_data['staffing_gaps'].head().to_string() if schedule_data['staffing_gaps'] is not None else 'None'}")
        app.logger.debug(f"Loaded gap_df (staffing_gaps) shape: {schedule_data['staffing_gaps'].shape if schedule_data['staffing_gaps'] is not None else 'None'}")
        app.logger.debug(f"Loaded forecast_df head: \n{schedule_data['forecast'].head().to_string() if schedule_data['forecast'] is not None else 'None'}")
        app.logger.debug(f"Loaded forecast_df shape: {schedule_data['forecast'].shape if schedule_data['forecast'] is not None else 'None'}")
        
        # Load current config
        with open('scheduling_config.json', 'r') as f:
            schedule_data['config'] = json.load(f)
        
        schedule_data['latest_results']['schedule_file'] = schedule_file_to_load
        schedule_data['latest_results']['gap_file'] = gap_file_to_load
        
        metrics = calculate_metrics()
        schedule_data['latest_results']['metrics'] = metrics
        
        app.logger.debug(f"Data for visualization - staffing_gaps columns: {schedule_data['staffing_gaps'].columns.tolist() if schedule_data['staffing_gaps'] is not None else 'None'}")
        app.logger.debug(f"Data for visualization - staffing_gaps head: \n{schedule_data['staffing_gaps'].head().to_string() if schedule_data['staffing_gaps'] is not None else 'None'}")
        app.logger.debug(f"Data for visualization - forecast columns: {schedule_data['forecast'].columns.tolist() if schedule_data['forecast'] is not None else 'None'}")
        app.logger.debug(f"Data for visualization - forecast head: \n{schedule_data['forecast'].head().to_string() if schedule_data['forecast'] is not None else 'None'}")

        # Generate visualization (this will be changed to save HTML and return path)
        # For now, it returns base64. This part will be updated after generate_visualization is modified.
        viz_data_or_path = generate_visualization() # This needs to become a path
        app.logger.debug(f"generate_visualization returned: {viz_data_or_path}")
        schedule_data['latest_results']['visualization'] = viz_data_or_path
        
        return jsonify({
            'status': 'success',
            'message': 'Data loaded successfully using latest files from outputs directory where available.',
            'metrics': metrics,
            'plotly_fig_path': viz_data_or_path, # This is the relative path to the HTML visualization
            'config': schedule_data['config'],
            'loaded_files': {
                'schedule': schedule_file_to_load,
                'gap': gap_file_to_load,
                'forecast': forecast_file_to_load
            }
        })
    
    except FileNotFoundError as fnf_error:
        app.logger.error(f"File not found during data loading: {str(fnf_error)}", exc_info=True)
        return jsonify({'status': 'error', 'message': f'Error loading data: File not found - {str(fnf_error)}'}), 400
    except pd.errors.EmptyDataError as ede_error:
        app.logger.error(f"Empty data error during data loading: {str(ede_error)}", exc_info=True)
        return jsonify({'status': 'error', 'message': f'Error loading data: File is empty or unreadable - {str(ede_error)}'}), 400
    except Exception as e:
        app.logger.error(f"Error loading data: {str(e)}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f'Error loading data: {str(e)}'
        }), 500

@app.route('/api/get_config_profiles', methods=['GET'])
def get_config_profiles():
    try:
        profiles = []
        if not os.path.exists('config_profiles'):
            os.makedirs('config_profiles')
        for filename in os.listdir('config_profiles'):
            if filename.endswith('.json'):
                profiles.append(filename[:-5])  # Remove .json extension
        
        return jsonify({
            'status': 'success',
            'profiles': profiles
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error loading profiles: {str(e)}'
        })

@app.route('/api/load_config_profile', methods=['POST'])
def load_config_profile():
    data = request.json
    profile_name = data.get('profile_name', '')
    
    try:
        print(f"Loading config profile: {profile_name}")
        profile_path = os.path.join('config_profiles', f"{profile_name}.json")
        with open(profile_path, 'r') as f:
            config = json.load(f)
        
        schedule_data['config'] = config
        
        return jsonify({
            'status': 'success',
            'message': f'Loaded profile: {profile_name}',
            'config': config
        })
    
    except Exception as e:
        print(f"Error loading profile: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': f'Error loading profile: {str(e)}'
        })

@app.route('/api/update_config', methods=['POST'])
def update_config():
    data = request.json
    config_updates = data.get('config', {})
    
    try:
        # Deep merge config updates
        deep_update(schedule_data['config'], config_updates)
        
        return jsonify({
            'status': 'success',
            'message': 'Configuration updated',
            'config': schedule_data['config']
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error updating config: {str(e)}'
        })

@app.route('/api/update_team_settings', methods=['POST'])
def update_team_settings():
    """Update team constraints settings"""
    data = request.json
    team_size = data.get('team_size', 12)
    enforce_team_start_times = data.get('enforce_team_start_times', True)
    allow_partial_teams = data.get('allow_partial_teams', True)
    team_start_time_strategy = data.get('team_start_time_strategy', 'weighted_distribution')
    
    try:
        # Ensure team_constraints exists in config
        if 'team_constraints' not in schedule_data['config']:
            schedule_data['config']['team_constraints'] = {}
            
        # Update team settings
        team_config = schedule_data['config']['team_constraints']
        team_config['default_team_size'] = int(team_size)
        team_config['enforce_team_start_times'] = enforce_team_start_times
        team_config['allow_partial_teams'] = allow_partial_teams
        team_config['team_start_time_strategy'] = team_start_time_strategy
        
        # Save configuration to disk
        with open('scheduling_config.json', 'w') as f:
            json.dump(schedule_data['config'], f, indent=2)
            
        return jsonify({
            'status': 'success',
            'message': 'Team settings updated successfully',
            'config': schedule_data['config']
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error updating team settings: {str(e)}'
        })

@app.route('/api/update_optimization_settings', methods=['POST'])
def update_optimization_settings():
    """Update optimization settings"""
    data = request.json
    
    try:
        # Extract optimization parameters
        iterations = data.get('iterations', 60)
        phase1_ratio = data.get('phase1_ratio', 0.5)
        max_moves_per_iteration = data.get('max_moves_per_iteration', 3)
        high_demand_weight = data.get('high_demand_weight', 0.5)
        low_demand_weight = data.get('low_demand_weight', 2.0)
        overnight_weight = data.get('overnight_weight', 2.5)
        
        # Ensure optimization exists in config
        if 'optimization' not in schedule_data['config']:
            schedule_data['config']['optimization'] = {}
            
        # Update optimization settings
        opt_config = schedule_data['config']['optimization']
        opt_config['iterations'] = int(iterations)
        opt_config['phase1_ratio'] = float(phase1_ratio)
        opt_config['max_moves_per_iteration'] = int(max_moves_per_iteration)
        opt_config['high_demand_period_weight'] = float(high_demand_weight)
        opt_config['low_demand_period_weight'] = float(low_demand_weight)
        opt_config['overnight_period_weight'] = float(overnight_weight)
        
        # Save configuration to disk
        with open('scheduling_config.json', 'w') as f:
            json.dump(schedule_data['config'], f, indent=2)
            
        return jsonify({
            'status': 'success',
            'message': 'Optimization settings updated successfully',
            'config': schedule_data['config']
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error updating optimization settings: {str(e)}'
        })

@app.route('/api/update_general_settings', methods=['POST'])
def update_general_settings():
    """Update general settings"""
    data = request.json
    
    try:
        # Extract general parameters
        shift_length = data.get('shift_length', 8.5)
        intervals_per_day = data.get('intervals_per_day', 48)
        use_dynamic_weights = data.get('use_dynamic_weights', True)
        high_demand_threshold = data.get('high_demand_threshold', 75)
        low_demand_threshold = data.get('low_demand_threshold', 25)
        
        # Ensure needed sections exist in config
        if 'constants' not in schedule_data['config']:
            schedule_data['config']['constants'] = {}
        if 'pattern_distribution' not in schedule_data['config']:
            schedule_data['config']['pattern_distribution'] = {}
        if 'demand_analysis' not in schedule_data['config']:
            schedule_data['config']['demand_analysis'] = {}
            
        # Update constants
        schedule_data['config']['constants']['shift_length'] = float(shift_length)
        schedule_data['config']['constants']['intervals_per_day'] = int(intervals_per_day)
        
        # Update pattern distribution
        schedule_data['config']['pattern_distribution']['use_dynamic_weights'] = use_dynamic_weights
        
        # Update demand analysis
        schedule_data['config']['demand_analysis']['high_demand_threshold_percentile'] = int(high_demand_threshold)
        schedule_data['config']['demand_analysis']['low_demand_threshold_percentile'] = int(low_demand_threshold)
        
        # Save configuration to disk
        with open('scheduling_config.json', 'w') as f:
            json.dump(schedule_data['config'], f, indent=2)
            
        return jsonify({
            'status': 'success',
            'message': 'General settings updated successfully',
            'config': schedule_data['config']
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error updating general settings: {str(e)}'
        })

@app.route('/api/get_day_off_settings', methods=['GET'])
def get_day_off_settings():
    """Get current day-off pattern settings"""
    try:
        # Ensure day_off_patterns section exists in config
        if 'day_off_patterns' not in schedule_data['config']:
            schedule_data['config']['day_off_patterns'] = {
                'allow_split_day_offs': False,
                'split_day_offs_percentage': 30,
                'allow_one_weekend_day': False,
                'one_weekend_day_percentage': 40
            }
            
        # Get current settings
        day_off_settings = schedule_data['config']['day_off_patterns']
        
        return jsonify({
            'status': 'success',
            'day_off_settings': day_off_settings
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error getting day-off pattern settings: {str(e)}'
        })

@app.route('/api/update_day_off_settings', methods=['POST'])
def update_day_off_settings():
    """Update day-off pattern settings"""
    data = request.json
    
    try:
        # Extract day-off pattern parameters
        allow_split_day_offs = data.get('allow_split_day_offs', False)
        split_percentage = data.get('split_percentage', 30)
        allow_one_weekend_day = data.get('allow_one_weekend_day', False)
        one_weekend_day_percentage = data.get('one_weekend_day_percentage', 40)
        
        # Ensure day_off_patterns section exists in config
        if 'day_off_patterns' not in schedule_data['config']:
            schedule_data['config']['day_off_patterns'] = {}
            
        # Update day-off pattern settings
        schedule_data['config']['day_off_patterns']['allow_split_day_offs'] = allow_split_day_offs
        schedule_data['config']['day_off_patterns']['split_day_offs_percentage'] = int(split_percentage)
        schedule_data['config']['day_off_patterns']['allow_one_weekend_day'] = allow_one_weekend_day
        schedule_data['config']['day_off_patterns']['one_weekend_day_percentage'] = int(one_weekend_day_percentage)
        
        # Update the global DAY_OFF_PATTERNS variable based on the settings
        global DAY_OFF_PATTERNS
        
        # Build pattern list based on enabled options
        patterns = CONSECUTIVE_DAY_OFF_PATTERNS.copy()
        
        if allow_split_day_offs:
            # Add split patterns
            split_percentage_int = int(split_percentage)
            split_patterns_to_include = max(1, int(len(SPLIT_DAY_OFF_PATTERNS) * split_percentage_int / 100))
            patterns.extend(SPLIT_DAY_OFF_PATTERNS[:split_patterns_to_include])
            
        if allow_one_weekend_day:
            # Add one weekend day patterns
            patterns.extend(ONE_WEEKEND_DAY_OFF_PATTERNS)
            
        # If no special patterns are enabled, use only consecutive patterns
        if not allow_split_day_offs and not allow_one_weekend_day:
            patterns = CONSECUTIVE_DAY_OFF_PATTERNS
            
        DAY_OFF_PATTERNS = patterns
        
        # Save configuration to disk
        with open('scheduling_config.json', 'w') as f:
            json.dump(schedule_data['config'], f, indent=2)
            
        return jsonify({
            'status': 'success',
            'message': 'Day-off pattern settings updated successfully',
            'config': schedule_data['config']
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error updating day-off pattern settings: {str(e)}'
        })

@app.route('/api/save_config', methods=['POST'])
def save_config():
    data = request.json
    profile_name = data.get('profile_name', '')
    overstaffing_ratio = data.get('overstaffing_ratio', 1.0)
    
    try:
        if not profile_name:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            profile_name = f"custom_config_{timestamp}"
        
        profile_path = os.path.join('config_profiles', f"{profile_name}.json")
        if not os.path.exists('config_profiles'):
            os.makedirs('config_profiles')
        
        # Update the config with the new overstaffing_ratio
        schedule_data['config']['constants']['overstaffing_ratio'] = float(overstaffing_ratio)
        
        with open(profile_path, 'w') as f:
            json.dump(schedule_data['config'], f, indent=2)
        
        # Also update the main config file
        with open('scheduling_config.json', 'w') as f:
            json.dump(schedule_data['config'], f, indent=2)
        
        return jsonify({
            'status': 'success',
            'message': f'Configuration saved as: {profile_name}'
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error saving config: {str(e)}'
        })

app.logger.info("Attempting to define route: /test/hoop_config_save_works_now")
@app.route('/test/hoop_config_save_works_now', methods=['POST'])
def save_hoop_config():
    app.logger.info("ROUTE HIT: /test/hoop_config_save_works_now (POST) - Saving HOOP data")
    """API endpoint to save Hours of Operation (HOOP) settings."""
    try:
        new_hoop_data = request.json
        app.logger.info(f"Received data for /test/hoop_config_save_works_now: {new_hoop_data}")
        config_path = 'scheduling_config.json'
        config_data = {}

        # Read existing config
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config_data = json.load(f)
        else:
            # If config file doesn't exist, we'll be creating it with the HOOP data.
            # Initialize with an empty dict, the hours_of_operation key will be added.
            app.logger.warning(f"Configuration file {config_path} not found. A new one will be created with HOOP settings.")

        # Update HOOP section
        config_data['hours_of_operation'] = new_hoop_data
        
        # Write updated config
        with open(config_path, 'w') as f:
            json.dump(config_data, f, indent=4) # Using indent=4 as per example
            
        app.logger.info(f"HOOP settings saved successfully to {config_path}")
        return jsonify({'status': 'success', 'message': 'HOOP settings saved successfully'}), 200
        
    except Exception as e:
        app.logger.error(f"Error saving HOOP settings: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': str(e)}), 500
app.logger.info("Defined route: /test/hoop_config_save_works_now")
app.logger.info("Attempting to define route: /test/hoop_config_works_now")
@app.route('/test/hoop_config_works_now', methods=['GET'])
def get_hoop_config_data():
    app.logger.info("ROUTE HIT: /test/hoop_config_works_now (GET) - Serving full HOOP data")
    config_path = 'scheduling_config.json'
    days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    default_day_hoop = {"start_time": "00:00", "end_time": "00:00", "is_operational": False}
    default_hoop_structure = {
        "is_24_7": False,
        "days": {day: default_day_hoop.copy() for day in days_of_week}
    }

    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        hoop_config = config.get('hours_of_operation')
        
        # Validate the structure of hoop_config
        valid_hoop = False
        if isinstance(hoop_config, dict) and \
           'is_24_7' in hoop_config and isinstance(hoop_config['is_24_7'], bool) and \
           'days' in hoop_config and isinstance(hoop_config['days'], dict):
            all_days_valid = True
            for day_name_expected in days_of_week: # days_of_week is defined above
                day_data = hoop_config['days'].get(day_name_expected)
                if not (isinstance(day_data, dict) and \
                        'start_time' in day_data and isinstance(day_data['start_time'], str) and \
                        'end_time' in day_data and isinstance(day_data['end_time'], str) and \
                        'is_operational' in day_data and isinstance(day_data['is_operational'], bool)):
                    all_days_valid = False
                    app.logger.debug(f"Validation failed for day: {day_name_expected}, data: {day_data}")
                    break
            if all_days_valid:
                valid_hoop = True

        if not valid_hoop:
            if hoop_config is None:
                app.logger.warning("'hours_of_operation' key not found in config. Returning default structure.")
            else:
                app.logger.warning(f"'hours_of_operation' found but has invalid structure: {hoop_config}. Returning default structure.")
            return jsonify(default_hoop_structure), 200
            
        app.logger.info(f"Successfully loaded valid HOOP data: {hoop_config}")
        return jsonify(hoop_config), 200
        
    except FileNotFoundError:
        app.logger.error(f"'{config_path}' not found.")
        return jsonify({"error": "Configuration file not found.", "hours_of_operation": default_hoop_structure}), 404
        
    except json.JSONDecodeError as e:
        app.logger.error(f"Error decoding JSON from '{config_path}': {e}")
        return jsonify({"error": f"Invalid JSON in configuration file: {str(e)}", "hours_of_operation": default_hoop_structure}), 500
        
    except Exception as e:
        app.logger.error(f"Unexpected error in get_hoop_config_data: {e}", exc_info=True)
        return jsonify({"error": f"An unexpected error occurred: {str(e)}", "hours_of_operation": default_hoop_structure}), 500
app.logger.info("Defined route: /test/hoop_config_works_now")

# Scheduler helper functions
def run_direct_optimization(idp_file, config=None):
    """
    Run scheduling optimization directly from IDP file without using external process
    Returns tuple: (schedule_file, gap_file, metrics)
    """
    logging.info(f"Running direct optimization using IDP file: {idp_file}")
    
    # Use provided config or load default
    if config is None or not isinstance(config, dict):
        logging.warning(f"No valid config provided, loading default configuration")
        config = load_scheduler_config()
    
    # Check if config is still None or missing required fields
    if config is None or "constants" not in config:
        logging.error(f"Failed to load valid configuration")
        return None, None, None, "Failed to load valid configuration"
    
    # Set constants from config
    try:
        shift_length = config["constants"]["shift_length"]
        shift_intervals = int(shift_length * 2)  # 30-minute intervals
        intervals_per_day = config["constants"]["intervals_per_day"]
    except (KeyError, TypeError) as e:
        logging.error(f"Missing required configuration parameters: {str(e)}")
        return None, None, None, f"Missing required configuration parameters: {str(e)}"
    
    # Load data
    forecast_df, account_fte_df, team_restrictions_df, allowed_start_times = load_scheduling_data(idp_file)
    if forecast_df is None:
        return None, None, None, "Failed to load scheduling data"
    
    # Process required staff
    required_staff = process_required_staff(forecast_df)
    
    # Get days and times
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
    
    # Get total agents
    try:
        total_agents = account_fte_df.loc[0, 'Current_FTE']
    except:
        logging.error("Error reading Current_FTE from account_fte.csv")
        return None, None, None, "Error reading Current_FTE from account_fte.csv"
    
    # Create initial agent schedules
    agent_schedules = create_agent_schedules(allowed_start_times, required_staff, total_agents, config)
    
    # Optimize schedules
    iterations = config["optimization"]["iterations"]
    final_staffing_levels, final_staffing_gaps, metrics = optimize_schedules(
        agent_schedules, required_staff, allowed_start_times, days, times, config)
    
    # Generate timestamp for unique filenames
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Define filenames with timestamp
    agent_schedule_file = f'agent_schedules_perfect_{timestamp}.csv'
    gap_analysis_file = f'staffing_gap_analysis_perfect_{timestamp}.csv'
    
    # Save agent schedules
    with open(agent_schedule_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Agent', 'Start Time', 'Pattern', 'Days Working'])
        
        for agent_name, schedule in agent_schedules.items():
            start_time = schedule['start_time']
            pattern_idx = schedule['pattern_idx']
            days_working = ','.join(schedule['work_days'])
            writer.writerow([agent_name, start_time, pattern_idx, days_working])
    
    logging.info(f"Saved agent schedules to {agent_schedule_file}")
    
    # Save staffing gap analysis
    with open(gap_analysis_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Time'] + days)
        
        for time in times:
            row = [time]
            for day in days:
                row.append(final_staffing_gaps[day][time])
            writer.writerow(row)
    
    logging.info(f"Saved staffing gap analysis to {gap_analysis_file}")
    
    # Generate HTML visualization
    html_content = f"""
    <html>
    <head>
        <title>Staffing Schedule View</title>
        <style>
            table {{ border-collapse: collapse; width: 100%; margin-bottom: 20px; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
            th {{ background-color: #f2f2f2; }}
            .understaffed {{ background-color: #ffcccc; }}
            .overstaffed {{ background-color: #ccffcc; }}
            .balanced {{ background-color: #e6f7ff; }}
            .team-section {{ margin-bottom: 30px; }}
            .team-table {{ width: 100%; margin-top: 10px; }}
            .team-header {{ background-color: #e6e6e6; font-weight: bold; }}
        </style>
    </head>
    <body>
        <h1>Staffing Schedule View</h1>
        <h2>Metrics</h2>
        <ul>
            <li>Coverage Ratio: {metrics['coverage_ratio'] * 100:.2f}%</li>
            <li>Understaffed Intervals: {metrics['understaffed_count']}</li>
            <li>Balanced Intervals: {metrics['balanced_count']}</li>
            <li>Overstaffed Intervals: {metrics['overstaffed_count']}</li>
            <li>Total Absolute Gap: {metrics['total_gap']}</li>
            <li>Team Size: {config.get("team_constraints", {}).get("default_team_size", 12)} agents per team</li>
            <li>Using Configuration File: Yes</li>
        </ul>
        <h2>Pattern Distribution</h2>
        <ul>
    """
    
    for i, count in enumerate(metrics['pattern_distribution']):
        pattern = DAY_OFF_PATTERNS[i]
        html_content += f"<li>{pattern['name']}: {count} agents</li>\n"
    
    html_content += """
        </ul>
        <h2>Team Assignments</h2>
    """
    
    # Group agents by team
    teams = {}
    for agent_name, schedule in agent_schedules.items():
        team = schedule.get('team', 'Unassigned')
        if team not in teams:
            teams[team] = []
        teams[team].append(agent_name)
    
    # Sort teams by name
    sorted_teams = sorted(teams.keys())
    
    # Add team tables
    for team_name in sorted_teams:
        html_content += f"""
        <div class='team-section'>
        <h3>{team_name}</h3>
        <table class='team-table'>
        <tr class='team-header'>
        <th>Agent</th>
        <th>Start Time</th>
        <th>Work Days</th>
        <th>Off Days</th>
        </tr>
        """
        
        # Sort agents by name
        sorted_agents = sorted(teams[team_name])
        
        for agent_name in sorted_agents:
            schedule = agent_schedules[agent_name]
            start_time = schedule['start_time']
            work_days = ", ".join(schedule['work_days'])
            off_days = ", ".join(schedule['off_days'])
            
            html_content += f"""
            <tr>
            <td>{agent_name}</td>
            <td>{start_time}</td>
            <td>{work_days}</td>
            <td>{off_days}</td>
            </tr>
            """
        
        html_content += """
        </table>
        </div>
        """
    
    html_content += """
        <h2>Staffing Schedule</h2>
        <table>
        <tr>
        <th>Time</th>
        <th>Monday</th>
        <th>Tuesday</th>
        <th>Wednesday</th>
        <th>Thursday</th>
        <th>Friday</th>
        <th>Saturday</th>
        <th>Sunday</th>
        </tr>
    """
    
    # Add staffing schedule rows
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
    
    for time in times:
        html_content += f"<tr>\n<td>{time}</td>\n"
        
        for day in days:
            staff = final_staffing_levels[day][time]
            required = required_staff[day][time]
            gap = final_staffing_gaps[day][time]
            
            css_class = "balanced"
            if gap < 0:
                css_class = "understaffed"
            elif gap > 0:
                css_class = "overstaffed"
                
            html_content += f"<td class=\"{css_class}\">{final_staffing_levels[day][time]} / {required_staff[day][time]}</td>\n"
        
        html_content += "</tr>\n"
    
    html_content += """
        </table>
        </body>
        </html>
    """
    
    # Save HTML visualization
    html_file = f'idp_schedule_view_perfect_{timestamp}.html'
    with open(html_file, 'w') as f:
        f.write(html_content)
    
    logging.info(f"Saved HTML visualization to {html_file}")
    
    return agent_schedule_file, gap_analysis_file, metrics, None

@app.route('/api/optimize_from_idp', methods=['POST'])
def optimize_from_idp():
    """API endpoint to run optimization directly from IDP file"""
    try:
        data = request.json
        idp_file = data.get('idp_file', 'idp_forecast.csv')
        
        print(f"Running optimization from IDP file: {idp_file}")
        
        # Make sure we have a valid config
        if schedule_data['config'] is None:
            logging.info("No configuration found, loading default configuration")
            schedule_data['config'] = load_scheduler_config()
        
        # Double check we have a valid config
        if not schedule_data['config'] or not isinstance(schedule_data['config'], dict):
            error_message = "Failed to load valid configuration"
            logging.error(error_message)
            return jsonify({
                'status': 'error',
                'message': error_message
            })
            
        # Save current config to use for optimization
        try:
            with open('scheduling_config.json', 'w') as f:
                json.dump(schedule_data['config'], f, indent=2)
            logging.info("Saved configuration to scheduling_config.json")
        except Exception as e:
            logging.warning(f"Could not save configuration: {str(e)}")
        
        # Run optimization directly
        schedule_file, gap_file, metrics, error = run_direct_optimization(idp_file, schedule_data['config'])
        
        if error:
            return jsonify({
                'status': 'error',
                'message': error
            })
        
        if not schedule_file or not gap_file:
            return jsonify({
                'status': 'error',
                'message': 'Optimization did not generate output files'
            })
        
        # Load the new data with explicit logging
        print(f"Loading fresh IDP optimization results from newly created files")
        try:
            # Force reload all data to ensure freshness
            schedule_data['agent_schedules'] = pd.read_csv(schedule_file)
            schedule_data['staffing_gaps'] = pd.read_csv(gap_file)
            
            # Load forecast data
            schedule_data['forecast'] = pd.read_csv(idp_file)
            
            # Update latest results
            schedule_data['latest_results']['schedule_file'] = schedule_file
            schedule_data['latest_results']['gap_file'] = gap_file
            schedule_data['latest_results']['metrics'] = metrics
            
            # Generate completely fresh visualization
            plt.close('all')  # Ensure all previous plots are closed
            viz_data = generate_visualization()
            schedule_data['latest_results']['visualization'] = viz_data
            
            print(f"Successfully loaded fresh IDP optimization data and generated new visualization")
        except Exception as load_error:
            print(f"Error refreshing data after IDP optimization: {str(load_error)}")
            traceback.print_exc()
        
        return jsonify({
            'status': 'success',
            'message': 'Optimization completed successfully',
            'schedule_file': schedule_file,
            'gap_file': gap_file,
            'metrics': metrics,
            'visualization': viz_data
        })
    
    except Exception as e:
        print(f"Error running optimization from IDP: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': f'Error running optimization from IDP: {str(e)}'
        })

@app.route('/api/run_optimization', methods=['POST'])
def run_optimization():
    try:
        app.logger.info("Received request for /api/run_optimization")
        
        # Ensure the main config is saved, as some underlying processes might read it,
        # though run_optimization_core should primarily use the passed config_data.
        try:
            with open('scheduling_config.json', 'w') as f:
                json.dump(schedule_data['config'], f, indent=2)
            app.logger.info("Saved current in-memory config to scheduling_config.json before optimization.")
        except Exception as e_save_cfg:
            app.logger.warning(f"Could not save config to scheduling_config.json before optimization: {e_save_cfg}")

        use_integrated = request.json.get('use_integrated', True)
        app.logger.info(f"use_integrated flag is: {use_integrated}")

        if use_integrated:
            app.logger.info("Running optimization using run_optimization_core (integrated path)")
            
            results = run_optimization_core(
                config_data=deepcopy(schedule_data['config']),
                output_dir_override='outputs', # Save to 'outputs' directory
                simulation_id=None # Indicates a main optimization run
            )

            error_message_from_core = None
            if len(results) == 5: # Error case from run_optimization_core
                schedule_file, gap_file, metrics_file, viz_html_file, error_message_from_core = results
            elif len(results) == 4: # Success case
                schedule_file, gap_file, metrics_file, viz_html_file = results
            else:
                error_message_from_core = "Unexpected number of results from run_optimization_core"
                schedule_file, gap_file, metrics_file, viz_html_file = None, None, None, None

            if error_message_from_core:
                app.logger.error(f"Error from run_optimization_core: {error_message_from_core}")
                return jsonify({'status': 'error', 'message': error_message_from_core})

            if not all([schedule_file, gap_file, metrics_file, viz_html_file]):
                err_msg = "Optimization core did not return all expected file paths."
                app.logger.error(err_msg)
                return jsonify({'status': 'error', 'message': err_msg})

            app.logger.info(f"Optimization core completed. Schedule: {schedule_file}, Gap: {gap_file}, Metrics: {metrics_file}, HTML Viz: {viz_html_file}")

            metrics_content = None
            if metrics_file and os.path.exists(metrics_file):
                try:
                    with open(metrics_file, 'r') as f:
                        metrics_content = json.load(f)
                except Exception as e_load_metrics:
                    app.logger.error(f"Failed to load metrics from {metrics_file}: {e_load_metrics}", exc_info=True)
                    return jsonify({'status': 'error', 'message': f"Failed to load metrics from {metrics_file}"})
            else:
                err_msg = f"Metrics file not found or not specified: {metrics_file}"
                app.logger.error(err_msg)
                return jsonify({'status': 'error', 'message': err_msg})
            
            try:
                app.logger.info(f"Loading fresh data from newly created files: {schedule_file}, {gap_file}")
                schedule_data['agent_schedules'] = pd.read_csv(schedule_file)
                schedule_data['staffing_gaps'] = pd.read_csv(gap_file)
                
                # Ensure forecast data is loaded for context if needed by other parts
                # The primary forecast file for optimization is handled by run_optimization_core
                if os.path.exists('idp_forecast_with_day.csv'):
                    schedule_data['forecast'] = pd.read_csv('idp_forecast_with_day.csv')
                else:
                    app.logger.warning("'idp_forecast_with_day.csv' not found, schedule_data['forecast'] may be stale.")

                schedule_data['latest_results']['schedule_file'] = schedule_file
                schedule_data['latest_results']['gap_file'] = gap_file
                schedule_data['latest_results']['metrics'] = metrics_content
                schedule_data['latest_results']['visualization'] = viz_html_file # Path to HTML viz

                app.logger.info(f"Successfully updated schedule_data. Visualization path: {viz_html_file}")

            except Exception as e_update:
                app.logger.error(f"Error updating schedule_data after optimization: {str(e_update)}", exc_info=True)
                return jsonify({'status': 'error', 'message': f'Error processing optimization results: {str(e_update)}'})

            return jsonify({
                'status': 'success',
                'message': 'Optimization completed successfully using run_optimization_core.',
                'schedule_file': schedule_file,
                'gap_file': gap_file,
                'metrics': metrics_content,
                'visualization': viz_html_file # Path to HTML file
            })

        else: # Original path for use_integrated = False
            app.logger.info("Running optimization using external perfect_scheduling.py script")
            # This path is not modified to use run_optimization_core as per specific instructions for Task 1.1
            # It will continue to save files to the root directory unless perfect_scheduling.py is changed.
            # For full compliance with "all optimization outputs ... to be saved in the outputs directory",
            # this branch would also need adjustment (e.g., call perfect_scheduling_optimized.py with output_dir).
            
            with open('scheduling_config.json', 'w') as f:
                json.dump(schedule_data['config'], f, indent=2)
            
            # Consider changing this to perfect_scheduling_optimized.py and passing output_dir if this path is still used.
            os.system('python perfect_scheduling.py')
            
            schedule_files = [f for f in os.listdir('.') if f.startswith('agent_schedules_perfect_') and f.endswith('.csv')]
            gap_files = [f for f in os.listdir('.') if f.startswith('staffing_gap_analysis_perfect_') and f.endswith('.csv')]
            
            if not schedule_files or not gap_files:
                return jsonify({
                    'status': 'error',
                    'message': 'Optimization (external script) did not generate output files in root'
                })
            
            schedule_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
            gap_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
            
            schedule_file = schedule_files[0]
            gap_file = gap_files[0]
            
            schedule_data['agent_schedules'] = pd.read_csv(schedule_file)
            schedule_data['staffing_gaps'] = pd.read_csv(gap_file)
            metrics = calculate_metrics() # Uses data from root files
            
            app.logger.info(f"External optimization completed: {schedule_file}, {gap_file} (from root)")
            
            plt.close('all')
            viz_data = generate_visualization() # Uses data from root files, generates base64
            
            schedule_data['latest_results']['schedule_file'] = schedule_file
            schedule_data['latest_results']['gap_file'] = gap_file
            schedule_data['latest_results']['metrics'] = metrics
            schedule_data['latest_results']['visualization'] = viz_data

            return jsonify({
                'status': 'success',
                'message': 'Optimization (external script) completed successfully.',
                'schedule_file': schedule_file,
                'gap_file': gap_file,
                'metrics': metrics,
                'visualization': viz_data
            })
    
    except Exception as e:
        app.logger.error(f"Error in /api/run_optimization: {str(e)}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f'Error running optimization: {str(e)}'
        })

@app.route('/api/run_advisor', methods=['POST'])
def run_advisor():
    try:
        schedule_file = schedule_data['latest_results']['schedule_file']
        gap_file = schedule_data['latest_results']['gap_file']
        
        if not schedule_file or not gap_file:
            return jsonify({
                'status': 'error',
                'message': 'No schedule data available'
            })
        
        # Run the schedule advisor
        cmd = f'python schedule_advisor.py --schedule "{schedule_file}" --gaps "{gap_file}" --forecast "idp_forecast_with_day.csv" --optimize --output "config_profiles/advisor_suggestion.json"'
        os.system(cmd)
        
        # Load the advisor's suggested config
        with open('config_profiles/advisor_suggestion.json', 'r') as f:
            advisor_config = json.load(f)
        
        # Calculate the differences
        differences = []
        for section in advisor_config:
            if section in schedule_data['config']:
                for param in advisor_config[section]:
                    if param in schedule_data['config'][section]:
                        if advisor_config[section][param] != schedule_data['config'][section][param]:
                            differences.append({
                                'section': section,
                                'parameter': param,
                                'current': schedule_data['config'][section][param],
                                'suggested': advisor_config[section][param]
                            })
        
        return jsonify({
            'status': 'success',
            'message': 'Advisor ran successfully',
            'config': advisor_config,
            'differences': differences
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error running advisor: {str(e)}'
        })

# Additional scheduler functions from perfect_scheduler.py

def is_agent_shift_strictly_within_hoop(agent_start_time_str, agent_work_days_list, required_staff, config):
    """
    Checks if ALL intervals of an agent's shift have required_staff > 0.
    """
    shift_length_hours = config["constants"]["shift_length"]
    shift_intervals_count = int(shift_length_hours * 2)
    intervals_per_day_count = config["constants"]["intervals_per_day"] # Should be 48
    days_of_week_ordered = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    start_h, start_m = map(int, agent_start_time_str.split(':'))
    base_start_interval_idx = start_h * 2 + (start_m // 30)

    for start_day_str in agent_work_days_list:
        if start_day_str not in days_of_week_ordered:
            # This should ideally not happen if work_days are always valid
            logging.warning(f"HOOP Check: Invalid day '{start_day_str}' in work_days for agent starting {agent_start_time_str}.")
            return False

        start_day_numeric_idx = days_of_week_ordered.index(start_day_str)

        for i_offset in range(shift_intervals_count):
            # This is the i-th interval *of the shift*
            current_shift_interval_offset = base_start_interval_idx + i_offset
            
            # Determine the actual day and interval index for this part of the shift
            day_offset_from_start_day = current_shift_interval_offset // intervals_per_day_count
            actual_day_numeric_idx = (start_day_numeric_idx + day_offset_from_start_day) % 7
            actual_day_str = days_of_week_ordered[actual_day_numeric_idx]
            
            actual_interval_idx_within_day = current_shift_interval_offset % intervals_per_day_count
            
            h = actual_interval_idx_within_day // 2
            m = (actual_interval_idx_within_day % 2) * 30
            time_str_of_interval = f"{h:02d}:{m:02d}"

            if actual_day_str not in required_staff or \
               time_str_of_interval not in required_staff[actual_day_str] or \
               required_staff[actual_day_str][time_str_of_interval] == 0:
                logging.info(f"HOOP Violation Check: Shift starting {agent_start_time_str} on {start_day_str} (work days: {agent_work_days_list}) would cover {actual_day_str} {time_str_of_interval} where required_staff is 0. Shift invalid.")
                return False
    return True

def time_to_interval(time_str):
    """Convert time string to interval index"""
    hours, minutes = map(int, time_str.split(':'))
    return hours * 2 + (minutes // 30)

def load_scheduler_config():
    """Load configuration from scheduling_config.json file"""
    config_path = 'scheduling_config.json'
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = json.load(f)
            logging.info(f"Loaded configuration from {config_path}")
            return config
        else:
            # If file doesn't exist, create it with default values
            default_config = get_default_config()
            with open(config_path, 'w') as f:
                json.dump(default_config, f, indent=2)
            logging.info(f"Created new configuration file {config_path} with default values")
            return default_config
    except Exception as e:
        logging.error(f"Error loading/creating configuration: {str(e)}")
        # Always return a valid configuration
        return get_default_config()

def calculate_staffing_levels(agent_schedules, days, times, config, required_staff):
    """
    Calculate staffing levels for each day and time based on agent schedules.
    Only counts staff for intervals where required_staff > 0.
    Returns a nested dictionary: {day: {time: staffing_level}}
    """
    # Get constants from config
    shift_length = config["constants"]["shift_length"]
    shift_intervals = int(shift_length * 2)  # 30-minute intervals
    intervals_per_day = config["constants"]["intervals_per_day"]
    
    # Initialize staffing levels with zeros
    staffing_levels = {}
    for day in days:
        staffing_levels[day] = {}
        for time in times:
            staffing_levels[day][time] = 0
    
    # Add agent contributions to staffing levels
    for agent_name, schedule in agent_schedules.items():
        # Get agent's working days and start time
        work_days = schedule['work_days']
        start_time = schedule['start_time']
        
        # Get start interval
        start_hour, start_minute = map(int, start_time.split(':'))
        start_interval = start_hour * 2 + (start_minute // 30)
        
        # Calculate end interval (considering the shift length)
        end_interval = (start_interval + shift_intervals) % intervals_per_day
        
        # Add agent to staffing levels for each working day
        for day in work_days:
            # Skip if day is not in the days list
            if day not in staffing_levels:
                continue
                
            # Add agent to all intervals in their shift
            if start_interval < end_interval:
                # Normal shift within the same day
                for i in range(start_interval, end_interval):
                    hour = i // 2
                    minute = (i % 2) * 30
                    time = f"{hour:02d}:{minute:02d}"
                    if time in staffing_levels[day] and required_staff[day][time] > 0:
                        staffing_levels[day][time] += 1
            else:
                # Shift crosses midnight
                # First part (start to midnight)
                for i in range(start_interval, intervals_per_day):
                    hour = i // 2
                    minute = (i % 2) * 30
                    time = f"{hour:02d}:{minute:02d}"
                    if time in staffing_levels[day] and required_staff[day][time] > 0:
                        staffing_levels[day][time] += 1
                
                # Second part (midnight to end)
                for i in range(0, end_interval):
                    hour = i // 2
                    minute = (i % 2) * 30
                    time = f"{hour:02d}:{minute:02d}"
                    if time in staffing_levels[day] and required_staff[day][time] > 0:
                        staffing_levels[day][time] += 1
    
    return staffing_levels

def calculate_staffing_gaps(staffing_levels, required_staff, days, times):
    """
    Calculate staffing gaps (positive for overstaffed, negative for understaffed)
    Returns a nested dictionary: {day: {time: gap}}
    """
    staffing_gaps = {}
    for day in days:
        staffing_gaps[day] = {}
        for time in times:
            # Skip if day/time not in both dictionaries
            if day not in staffing_levels or time not in staffing_levels[day]:
                continue
            if day not in required_staff or time not in required_staff[day]:
                continue
                
            # Calculate gap (positive means overstaffed, negative means understaffed)
            staff = staffing_levels[day][time]
            required = required_staff[day][time]
            gap = staff - required
            staffing_gaps[day][time] = gap
    
    return staffing_gaps

def get_worst_gaps(staffing_gaps, days, times, understaffed=True):
    """
    Find the worst staffing gaps
    If understaffed=True, returns the most negative gaps (understaffed)
    If understaffed=False, returns the most positive gaps (overstaffed)
    Returns a list of tuples: [(day, time, gap), ...]
    """
    worst_gaps = []
    
    for day in days:
        if day not in staffing_gaps:
            continue
            
        for time in times:
            if time not in staffing_gaps[day]:
                continue
                
            gap = staffing_gaps[day][time]
            
            # Only collect gaps that match the criteria (understaffed or overstaffed)
            if (understaffed and gap < 0) or (not understaffed and gap > 0):
                worst_gaps.append((day, time, gap))
    
    # Sort by gap value (most negative first for understaffed, most positive first for overstaffed)
    worst_gaps.sort(key=lambda x: x[2], reverse=not understaffed)
    
    return worst_gaps

def get_agents_working_at(agent_schedules, day, time, config):
    """
    Get a list of agents working at the specified day and time
    Returns a list of agent names
    """
    # Get constants from config
    shift_length = config["constants"]["shift_length"]
    shift_intervals = int(shift_length * 2)  # 30-minute intervals
    intervals_per_day = config["constants"]["intervals_per_day"]
    
    # Convert time to interval
    hour, minute = map(int, time.split(':'))
    target_interval = hour * 2 + (minute // 30)
    
    # Find agents working at this time
    working_agents = []
    
    for agent_name, schedule in agent_schedules.items():
        # Skip if agent doesn't work on this day
        if day not in schedule['work_days']:
            continue
            
        # Get agent's start interval
        start_time = schedule['start_time']
        start_hour, start_minute = map(int, start_time.split(':'))
        start_interval = start_hour * 2 + (start_minute // 30)
        
        # Calculate end interval
        end_interval = (start_interval + shift_intervals) % intervals_per_day
        
        # Check if agent is working at the target interval
        if start_interval < end_interval:
            # Normal shift within the same day
            if start_interval <= target_interval < end_interval:
                working_agents.append(agent_name)
        else:
            # Shift crosses midnight
            if target_interval >= start_interval or target_interval < end_interval:
                working_agents.append(agent_name)
    
    return working_agents

def get_agent_coverage_count(agent_name, agent_schedules, staffing_gaps, days, times, config):
    """
    Count how many understaffed and overstaffed intervals an agent covers
    Returns a tuple: (understaffed_count, overstaffed_count)
    """
    understaffed_count = 0
    overstaffed_count = 0
    
    # Get agent's schedule
    schedule = agent_schedules[agent_name]
    work_days = schedule['work_days']
    
    # Check each working day
    for day in work_days:
        if day not in staffing_gaps:
            continue
            
        # Get times the agent is working
        agent_times = get_agent_working_times(agent_name, agent_schedules, times, day, config)
        
        # Count understaffed and overstaffed intervals
        for time in agent_times:
            if time not in staffing_gaps[day]:
                continue
                
            gap = staffing_gaps[day][time]
            
            if gap < 0:
                understaffed_count += 1
            elif gap > 0:
                overstaffed_count += 1
    
    return understaffed_count, overstaffed_count

def get_agent_working_times(agent_name, agent_schedules, times, day, config):
    """
    Get the times an agent is working on a specific day
    Returns a list of time strings
    """
    # Get constants from config
    shift_length = config["constants"]["shift_length"]
    shift_intervals = int(shift_length * 2)  # 30-minute intervals
    intervals_per_day = config["constants"]["intervals_per_day"]
    
    # Get agent's schedule
    schedule = agent_schedules[agent_name]
    work_days = schedule['work_days']
    
    # If agent doesn't work on this day, return empty list
    if day not in work_days:
        return []
    
    # Get agent's start interval
    start_time = schedule['start_time']
    start_hour, start_minute = map(int, start_time.split(':'))
    start_interval = start_hour * 2 + (start_minute // 30)
    
    # Calculate end interval
    end_interval = (start_interval + shift_intervals) % intervals_per_day
    
    # Get all times the agent is working
    working_times = []
    
    if start_interval < end_interval:
        # Normal shift within the same day
        for i in range(start_interval, end_interval):
            hour = i // 2
            minute = (i % 2) * 30
            time = f"{hour:02d}:{minute:02d}"
            if time in times:
                working_times.append(time)
    else:
        # Shift crosses midnight
        # First part (start to midnight)
        for i in range(start_interval, intervals_per_day):
            hour = i // 2
            minute = (i % 2) * 30
            time = f"{hour:02d}:{minute:02d}"
            if time in times:
                working_times.append(time)
        
        # Second part (midnight to end)
        for i in range(0, end_interval):
            hour = i // 2
            minute = (i % 2) * 30
            time = f"{hour:02d}:{minute:02d}"
            if time in times:
                working_times.append(time)
    
    return working_times

def optimize_schedules(agent_schedules, required_staff, allowed_start_times, days, times, config):
    """
    Optimize schedules using a two-phase approach:
    1. Ensure minimum coverage (Phase 1)
    2. Distribute excess staff evenly (Phase 2)
    
    With team constraints: All agents within the same team share the same start time
    """
    # Get constants from config
    shift_length = config["constants"]["shift_length"]
    shift_intervals = int(shift_length * 2)  # 30-minute intervals
    intervals_per_day = config["constants"]["intervals_per_day"]
    
    # Get team constraint settings
    enforce_team_start_times = config.get("team_constraints", {}).get("enforce_team_start_times", True)
    
    logging.info(f"Starting schedule optimization...")
    
    # Get optimization parameters from config
    iterations = config["optimization"]["iterations"]
    max_moves_per_iteration = config["optimization"]["max_moves_per_iteration"]
    
    # Define helper function to get valid start times
    def get_valid_start_times():
        return [st['time_str'] for st in allowed_start_times]
    
    # Get optimization parameters from config
    phase1_ratio = config["optimization"]["phase1_ratio"]
    
    # Group agents by team for team-based optimization
    teams = {}
    for agent_name, schedule in agent_schedules.items():
        team = schedule.get('team', 'Unassigned')
        if team not in teams:
            teams[team] = []
        teams[team].append(agent_name)
    
    # Phase 1: Ensure minimum coverage, focusing on critically unfilled required intervals
    phase1_iterations = int(iterations * phase1_ratio)
    logging.info(f"Starting Phase 1: Ensure minimum coverage ({phase1_iterations} iterations)")

    for iteration in range(phase1_iterations):
        staffing_levels = calculate_staffing_levels(agent_schedules, days, times, config, required_staff)
        staffing_gaps = calculate_staffing_gaps(staffing_levels, required_staff, days, times)
        
        all_understaffed_gaps = get_worst_gaps(staffing_gaps, days, times, understaffed=True)

        if not all_understaffed_gaps:
            logging.info(f"Phase 1 - Iteration {iteration+1}: No understaffed intervals.")
            break

        critical_unfilled = []
        other_understaffed = []
        for day_u, time_u, gap_u in all_understaffed_gaps:
            if required_staff[day_u][time_u] > 0 and staffing_levels[day_u][time_u] == 0:
                critical_unfilled.append({'day': day_u, 'time': time_u, 'gap': gap_u, 'required': required_staff[day_u][time_u]})
            elif gap_u < 0:
                other_understaffed.append({'day': day_u, 'time': time_u, 'gap': gap_u, 'required': required_staff[day_u][time_u]})
        
        critical_unfilled.sort(key=lambda x: x['required'], reverse=True) # Sort by most required
        intervals_to_address = critical_unfilled + other_understaffed # Prioritize critical

        if not intervals_to_address:
            logging.info(f"Phase 1 - Iteration {iteration+1}: No understaffed intervals to address.")
            break
        
        moved_agents_in_iteration = 0
        worst_overstaffed = get_worst_gaps(staffing_gaps, days, times, understaffed=False) # Get once per iteration

        for target_interval_info in intervals_to_address:
            if moved_agents_in_iteration >= max_moves_per_iteration:
                logging.debug(f"Phase 1 - Iteration {iteration+1}: Reached max_moves_per_iteration ({max_moves_per_iteration}).")
                break # Stop trying to fix more intervals in this iteration

            target_day = target_interval_info['day']
            target_time = target_interval_info['time']
            # target_gap = target_interval_info['gap'] # Actual gap for this specific interval

            # Calculate which start times would cover this specific target_day, target_time
            current_target_interval_idx = time_to_interval(target_time)
            covering_start_times = []
            valid_start_times = get_valid_start_times()
            for st_str in valid_start_times:
                st_interval = time_to_interval(st_str)
                end_interval = (st_interval + shift_intervals) % intervals_per_day
                if st_interval < end_interval:
                    if st_interval <= current_target_interval_idx < end_interval:
                        covering_start_times.append(st_str)
                else: # Shift crosses midnight
                    if current_target_interval_idx >= st_interval or current_target_interval_idx < end_interval:
                        covering_start_times.append(st_str)
            
            if not covering_start_times: # No start time can cover this, skip to next target interval
                continue

            # Try to move agents from overstaffed intervals
            # Limit moves for this specific target_interval_info to remaining allowed moves in iteration
            moves_for_this_target = 0
            max_moves_for_current_target = max_moves_per_iteration - moved_agents_in_iteration
            
            # Iterate over overstaffed source intervals
            for ovs_day, ovs_time, _ in worst_overstaffed:
                if moves_for_this_target >= max_moves_for_current_target or moved_agents_in_iteration >= max_moves_per_iteration:
                    break

                overstaffed_agents_at_source = get_agents_working_at(agent_schedules, ovs_day, ovs_time, config)
                
                # Group by team
                source_teams = {}
                for ag_name in overstaffed_agents_at_source:
                    team_name = agent_schedules[ag_name].get('team', 'Unassigned')
                    if team_name not in source_teams: source_teams[team_name] = []
                    source_teams[team_name].append(ag_name)
                
                team_keys_shuffled = list(source_teams.keys())
                random.shuffle(team_keys_shuffled)

                for team_name_to_move in team_keys_shuffled:
                    if moves_for_this_target >= max_moves_for_current_target or moved_agents_in_iteration >= max_moves_per_iteration:
                        break
                    
                    agents_in_team_at_source = source_teams[team_name_to_move]
                    if not agents_in_team_at_source: continue

                    # Check if all team agents (involved in the source overstaffing) work on the target_day
                    # This check might be too restrictive if we only move part of a team or individual agents
                    # For now, let's assume we are moving the team or individuals based on team_constraints config
                    
                    # Get current start time of the first agent (assuming team start times are consistent if enforced)
                    # If not enforced, each agent can be considered individually.
                    # For simplicity, let's pick one agent from the team at source to represent.
                    representative_agent = agents_in_team_at_source[0]
                    current_start_for_agent = agent_schedules[representative_agent]['start_time']

                    # Try changing start time for the representative_agent (or whole team if enforced)
                    if current_start_for_agent not in covering_start_times: # If current start doesn't already cover
                        new_potential_start = random.choice(covering_start_times)

                        # HOOP Check before applying start time change
                        # Get the work_days for the representative_agent (or all agents_to_actually_move if their patterns might differ)
                        # For simplicity, assume pattern (and thus work_days) of representative_agent is key
                        current_work_days = agent_schedules[representative_agent]['work_days']
                        if not is_agent_shift_strictly_within_hoop(new_potential_start, current_work_days, required_staff, config):
                            # logging.debug(f"HOOP Check FAIL (Phase 1 Start Change): Move of {representative_agent} to {new_potential_start} violates HOOP.")
                            continue # Skip this potential start time, try another overstaffed source or target

                        # Who to move: if enforce_team_start_times, move all in 'teams[team_name_to_move]'
                        # else, move 'representative_agent' or 'agents_in_team_at_source'
                        agents_to_actually_move = []
                        if config.get("team_constraints", {}).get("enforce_team_start_times", True) and team_name_to_move != 'Unassigned':
                            agents_to_actually_move = teams.get(team_name_to_move, [representative_agent]) # All members of this team
                        else: # Move only the agent(s) found at the overstaffed slot
                            agents_to_actually_move = [representative_agent] # Simplified: move one

                        for ag_to_move in agents_to_actually_move:
                            agent_schedules[ag_to_move]['start_time'] = new_potential_start
                        
                        num_moved_this_op = len(agents_to_actually_move)
                        moves_for_this_target += num_moved_this_op
                        moved_agents_in_iteration += num_moved_this_op
                        logging.debug(f"Moved {num_moved_this_op} agent(s) (e.g. {representative_agent} from team {team_name_to_move}) from {current_start_for_agent} to {new_potential_start} to cover {target_day} {target_time}")
                        
                        # After a successful move for this target_interval_info, we might want to break and re-evaluate all gaps.
                        # For now, continue to see if more moves can be made for this target or others in this iteration.
                        if moves_for_this_target >= max_moves_for_current_target or moved_agents_in_iteration >= max_moves_per_iteration:
                            break # from team_keys_shuffled loop
                        continue # To next team or next overstaffed source

                    # Try changing pattern for representative_agent (or agents_in_team_at_source)
                    # This part is more complex as pattern changes affect work_days
                    # For now, focus on start time changes for simplicity in this refactor.
                    # (Original pattern change logic could be adapted here if needed)

        logging.info(f"Phase 1 - Iteration {iteration+1}: Moved {moved_agents_in_iteration} agents in total. Addressing {len(intervals_to_address)} understaffed intervals.")
    
    # Phase 2: Distribute excess staff evenly with priority for lower demand periods
    phase2_iterations = iterations - phase1_iterations
    logging.info(f"Starting Phase 2: Distribute excess staff evenly with dynamic priorities ({phase2_iterations} iterations)")
    
    # Calculate average required staff for each time period across all days
    avg_required_by_time = {}
    for time in times:
        avg_required_by_time[time] = sum(required_staff[day][time] for day in days) / len(days)
    
    # Calculate time period weights
    high_demand_percentile = config["demand_analysis"]["high_demand_threshold_percentile"] / 100
    low_demand_percentile = config["demand_analysis"]["low_demand_threshold_percentile"] / 100
    high_demand_weight = config["optimization"]["high_demand_period_weight"]
    low_demand_weight = config["optimization"]["low_demand_period_weight"]
    overnight_weight = config["optimization"]["overnight_period_weight"]
    medium_min_weight = config["optimization"]["medium_demand_min_weight"]
    medium_max_weight = config["optimization"]["medium_demand_max_weight"]
    
    # Find min and max average required staff
    min_avg_required = min(avg_required_by_time.values()) if avg_required_by_time else 0
    max_avg_required = max(avg_required_by_time.values()) if avg_required_by_time else 0
    range_required = max_avg_required - min_avg_required
    
    # Sort demand periods for percentile calculation
    sorted_demand = sorted(avg_required_by_time.items(), key=lambda x: x[1])
    low_demand_cutoff = int(len(sorted_demand) * low_demand_percentile)
    high_demand_cutoff = int(len(sorted_demand) * high_demand_percentile)
    
    # Classify demand periods
    low_demand_times = [time for time, _ in sorted_demand[:low_demand_cutoff]]
    high_demand_times = [time for time, _ in sorted_demand[high_demand_cutoff:]]
    
    # Calculate weights for each time period
    time_weights = {}
    for time, avg_required in avg_required_by_time.items():
        # Default weight
        weight = 1.0
        
        if time in high_demand_times:
            weight = high_demand_weight
        elif time in low_demand_times:
            weight = low_demand_weight
            
            # Special case for overnight hours
            hour = int(time.split(':')[0])
            if 23 <= hour or hour <= 4:  # Late night and early morning
                weight = overnight_weight
        else:
            # Medium demand - scale based on normalized value
            if range_required > 0:
                normalized_value = (avg_required - min_avg_required) / range_required
                weight = medium_max_weight - (normalized_value * (medium_max_weight - medium_min_weight))
        
        time_weights[time] = weight
    
    # Log highest weighted times
    top_weighted_times = sorted(time_weights.items(), key=lambda x: x[1], reverse=True)[:10]
    logging.info(f"Top weighted times for optimization: {top_weighted_times}")
    
    for iteration in range(phase2_iterations):
        # Calculate current staffing levels and gaps
        staffing_levels = calculate_staffing_levels(agent_schedules, days, times, config, required_staff)
        staffing_gaps = calculate_staffing_gaps(staffing_levels, required_staff, days, times)
        
        # Find overstaffed intervals with priority based on weights
        all_overstaffed = []
        for day in days:
            for time in times:
                gap = staffing_gaps[day][time]
                if gap > 0:  # Overstaffed
                    priority_weight = time_weights.get(time, 1.0)
                    effective_gap = gap * priority_weight
                    all_overstaffed.append((day, time, gap, effective_gap))
        
        # Sort by effective gap (most overstaffed first based on weighted value)
        all_overstaffed.sort(key=lambda x: -x[3])
        
        if not all_overstaffed:
            logging.info(f"No overstaffed intervals left after {iteration} iterations in Phase 2")
            break
        
        # Focus on the worst overstaffed interval
        worst_day, worst_time, worst_gap, _ = all_overstaffed[0]
        
        # Find agents working at this overstaffed interval
        overstaffed_agents = get_agents_working_at(agent_schedules, worst_day, worst_time, config)
        
        # Group overstaffed agents by team
        overstaffed_teams = {}
        for agent_name in overstaffed_agents:
            team = agent_schedules[agent_name].get('team', 'Unassigned')
            if team not in overstaffed_teams:
                overstaffed_teams[team] = []
            overstaffed_teams[team].append(agent_name)
        
        # Try to move agents to more balanced times or days
        moved_agents = 0
        max_moves = min(max_moves_per_iteration, worst_gap)
        
        # Randomize team order for fairness
        team_keys = list(overstaffed_teams.keys())
        random.shuffle(team_keys)
        
        for team in team_keys:
            team_agents = overstaffed_teams[team]
            if not team_agents or moved_agents >= max_moves:
                continue
            
            # Try to find the best start time for the entire team
            best_team_improvement = 0
            best_team_start_time = None
            
            # Get current team start time (all should be the same)
            current_start = agent_schedules[team_agents[0]]['start_time']
            
            # Try each valid start time for the entire team
            for new_start in get_valid_start_times():
                if new_start == current_start:
                    continue
                
                # Temporarily change start time for all team members
                total_improvement = 0
                valid_for_hoop_this_new_start = True
                for agent_name in team_agents: # Check HOOP for all affected agents if team moves together
                    # Assume work_days remain the same for this start time evaluation
                    if not is_agent_shift_strictly_within_hoop(new_start, agent_schedules[agent_name]['work_days'], required_staff, config):
                        valid_for_hoop_this_new_start = False
                        break
                
                if not valid_for_hoop_this_new_start:
                    # logging.debug(f"HOOP Check FAIL (Phase 2 Start Change): Team {team} to {new_start} violates HOOP.")
                    # Revert temporary changes if any were made before check, or just skip
                    for agent_name_revert in team_agents: # Ensure all are reverted if loop broke
                         agent_schedules[agent_name_revert]['start_time'] = current_start
                    continue # This new_start is invalid for the team due to HOOP

                # If HOOP is fine, proceed to calculate improvement
                for agent_name in team_agents:
                    agent_schedules[agent_name]['start_time'] = new_start # Apply temporary change for scoring
                    
                    understaffed_before, overstaffed_before = get_agent_coverage_count(
                        agent_name, agent_schedules, staffing_gaps, days, times, config)
                    improvement = understaffed_before - overstaffed_before
                    total_improvement += improvement
                
                if total_improvement > best_team_improvement:
                    best_team_improvement = total_improvement
                    best_team_start_time = new_start
                
                # Revert temporary changes
                for agent_name in team_agents:
                    agent_schedules[agent_name]['start_time'] = current_start
            
            # Apply the best start time change if found
            if best_team_start_time:
                # Change start time for ALL agents in the same team (not just those working at overstaffed time)
                all_team_members = teams[team]
                for agent_name in all_team_members:
                    agent_schedules[agent_name]['start_time'] = best_team_start_time
                
                moved_agents += len(team_agents)
                logging.debug(f"Changed team {team} (all {len(all_team_members)} agents) start time from {current_start} to {best_team_start_time}")
                
                if moved_agents >= max_moves:
                    break
            
            # Try changing patterns individually (patterns don't affect team constraints)
            for agent_name in team_agents:
                if moved_agents >= max_moves:
                    break
                
                # Only try pattern changes, not start time changes
                current_pattern = agent_schedules[agent_name]['pattern_idx']
                best_improvement = 0
                best_pattern = None
                
                for pattern_idx, pattern in enumerate(DAY_OFF_PATTERNS):
                    if pattern_idx == current_pattern:
                        continue
                    
                    # Temporarily change pattern
                    original_pattern_idx_agent = agent_schedules[agent_name]['pattern_idx']
                    original_off_days_agent = agent_schedules[agent_name]['off_days']
                    original_work_days_agent = agent_schedules[agent_name]['work_days']

                    agent_schedules[agent_name]['pattern_idx'] = pattern_idx
                    agent_schedules[agent_name]['off_days'] = pattern['off_days']
                    agent_schedules[agent_name]['work_days'] = pattern['work_days']

                    # HOOP Check for new pattern
                    current_agent_start_time = agent_schedules[agent_name]['start_time']
                    if not is_agent_shift_strictly_within_hoop(current_agent_start_time, pattern['work_days'], required_staff, config):
                        # logging.debug(f"HOOP Check FAIL (Phase 2 Pattern Change): Agent {agent_name} with pattern {pattern['name']} violates HOOP.")
                        # Revert temporary pattern change before continuing loop
                        agent_schedules[agent_name]['pattern_idx'] = original_pattern_idx_agent
                        agent_schedules[agent_name]['off_days'] = original_off_days_agent
                        agent_schedules[agent_name]['work_days'] = original_work_days_agent
                        continue # This pattern is invalid due to HOOP

                    # Calculate improvement
                    understaffed_count, overstaffed_count = get_agent_coverage_count(
                        agent_name, agent_schedules, staffing_gaps, days, times, config)
                    
                    # For Phase 2, we want to INCREASE coverage in understaffed periods and DECREASE in overstaffed
                    improvement = understaffed_count - overstaffed_count
                    
                    if improvement > best_improvement:
                        best_improvement = improvement
                        best_pattern = pattern_idx
                
                # Revert temporary change
                agent_schedules[agent_name]['pattern_idx'] = current_pattern
                agent_schedules[agent_name]['off_days'] = DAY_OFF_PATTERNS[current_pattern]['off_days']
                agent_schedules[agent_name]['work_days'] = DAY_OFF_PATTERNS[current_pattern]['work_days']
                
                # Apply best pattern change if found
                if best_pattern is not None:
                    agent_schedules[agent_name]['pattern_idx'] = best_pattern
                    agent_schedules[agent_name]['off_days'] = DAY_OFF_PATTERNS[best_pattern]['off_days']
                    agent_schedules[agent_name]['work_days'] = DAY_OFF_PATTERNS[best_pattern]['work_days']
                    moved_agents += 1
                    logging.debug(f"Changed {agent_name} pattern from {current_pattern} to {best_pattern}")
        
        logging.info(f"Phase 2 - Iteration {iteration+1}: Moved {moved_agents} agents. Worst overstaffing: {worst_gap} on {worst_day} at {worst_time}")
    
    # Final staffing levels and gaps
    final_staffing_levels = calculate_staffing_levels(agent_schedules, days, times, config, required_staff)
    final_staffing_gaps = calculate_staffing_gaps(final_staffing_levels, required_staff, days, times)
    
    # Calculate metrics
    understaffed_count = 0
    overstaffed_count = 0
    balanced_count = 0
    total_gap = 0
    
    for day in days:
        for time in times:
            gap = final_staffing_gaps[day][time]
            total_gap += abs(gap)
            
            if gap < 0:
                understaffed_count += 1
            elif gap > 0:
                overstaffed_count += 1
            else:
                balanced_count += 1
    
    # Calculate coverage ratio
    total_required = 0
    total_scheduled = 0
    
    for day in days:
        for time in times:
            req = required_staff[day][time]
            total_required += req
            scheduled = final_staffing_levels[day][time]
            total_scheduled += min(scheduled, req)
    
    coverage_ratio = total_scheduled / total_required if total_required > 0 else 1.0
    
    # Calculate pattern distribution
    pattern_distribution = [0] * len(DAY_OFF_PATTERNS)
    for schedule in agent_schedules.values():
        pattern_idx = schedule['pattern_idx']
        pattern_distribution[pattern_idx] += 1
    
    logging.info(f"Optimization complete. Coverage ratio: {coverage_ratio:.2f}")
    logging.info(f"Understaffed intervals: {understaffed_count}, Balanced: {balanced_count}, Overstaffed: {overstaffed_count}")
    logging.info(f"Pattern distribution: {pattern_distribution}")
    
    return final_staffing_levels, final_staffing_gaps, {
        'coverage_ratio': coverage_ratio,
        'understaffed_count': understaffed_count,
        'balanced_count': balanced_count,
        'overstaffed_count': overstaffed_count,
        'total_gap': total_gap,
        'pattern_distribution': pattern_distribution
    }

# Helper functions
def calculate_metrics():
    """Calculate scheduling metrics from the staffing gaps data"""
    if schedule_data['staffing_gaps'] is None:
        return None
    
    gaps_df = schedule_data['staffing_gaps']
    app.logger.debug(f"calculate_metrics: gaps_df type: {type(gaps_df)}")
    if gaps_df is not None and not gaps_df.empty:
        app.logger.debug(f"calculate_metrics: gaps_df head:\n{gaps_df.head().to_string()}")
        app.logger.debug(f"calculate_metrics: gaps_df columns: {gaps_df.columns.tolist()}")
        app.logger.debug(f"calculate_metrics: gaps_df shape: {gaps_df.shape}")
    elif gaps_df is not None and gaps_df.empty:
        app.logger.warning("calculate_metrics: gaps_df is empty.")
    else:
        app.logger.error("calculate_metrics: gaps_df is None. Cannot proceed with metric calculation.")
        # Return early or default metrics if gaps_df is None
        return {
            'understaffed_count': 0, 'balanced_count': 0, 'overstaffed_count': 0,
            'total_gap': 0, 'coverage_ratio': 0, 'pattern_distribution': [],
            'worst_understaffed': [], 'worst_overstaffed': [],
            'error': 'Staffing gaps data is missing.'
        }
    
    # Calculate understaffed, balanced, and overstaffed counts
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    understaffed_count = 0
    balanced_count = 0
    overstaffed_count = 0
    total_gap = 0
    
    for day in days:
        if day in gaps_df.columns:
            app.logger.debug(f"calculate_metrics: Processing day {day} for metrics.")
            understaffed_count += (gaps_df[day] < 0).sum()
            balanced_count += (gaps_df[day] == 0).sum()
            overstaffed_count += (gaps_df[day] > 0).sum()
            total_gap += abs(gaps_df[day]).sum()
        else:
            app.logger.warning(f"calculate_metrics: Day '{day}' not found in gaps_df columns ({gaps_df.columns.tolist()}). Skipping for metric summation.")
    
    # Calculate coverage ratio from the forecast and gaps
    if schedule_data['forecast'] is not None:
        forecast_df = schedule_data['forecast']
        total_required = forecast_df['FTE'].sum()
        total_covered = total_required - (gaps_df[gaps_df[days] < 0][days].sum().sum() * -1) if not gaps_df[gaps_df[days] < 0][days].empty else total_required
        coverage_ratio = total_covered / total_required if total_required > 0 else 1.0
    else:
        coverage_ratio = 0
    
    # Calculate pattern distribution
    pattern_counts = [0] * len(DAY_OFF_PATTERNS)
    
    # Split the counts by pattern type
    consecutive_count = 0
    split_count = 0
    
    if schedule_data['agent_schedules'] is not None:
        if 'Pattern' in schedule_data['agent_schedules'].columns:
            for _, row in schedule_data['agent_schedules'].iterrows():
                pattern = row['Pattern']
                if 0 <= pattern < len(DAY_OFF_PATTERNS):
                    pattern_counts[pattern] += 1
                    
                    # Check the pattern type if available
                    if pattern < len(CONSECUTIVE_DAY_OFF_PATTERNS):
                        consecutive_count += 1
                    else:
                        split_count += 1
    
    # Find worst staffing issues
    worst_understaffed = []
    worst_overstaffed = []
    
    for day in days:
        if day in gaps_df.columns:
            for idx, row in gaps_df.iterrows():
                time = row['Time']
                gap = row[day]
                if gap < 0:
                    worst_understaffed.append((day, time, gap))
                elif gap > 0:
                    worst_overstaffed.append((day, time, gap))
    
    # Sort by gap value
    worst_understaffed.sort(key=lambda x: x[2])
    worst_overstaffed.sort(key=lambda x: x[2], reverse=True)
    
    # Get top 5 of each
    worst_understaffed = worst_understaffed[:5]
    worst_overstaffed = worst_overstaffed[:5]
    
    return {
        'understaffed_count': int(understaffed_count),
        'balanced_count': int(balanced_count),
        'overstaffed_count': int(overstaffed_count),
        'total_gap': int(total_gap),
        'coverage_ratio': float(coverage_ratio),
        'pattern_distribution': pattern_counts,
        'worst_understaffed': [f"{day} at {time}: {int(-gap)} agents short" for day, time, gap in worst_understaffed],
        'worst_overstaffed': [f"{day} at {time}: {int(gap)} excess agents" for day, time, gap in worst_overstaffed]
    }

def generate_visualization():
    """Generate visualizations of staffing levels vs. requirements, save as HTML and return path."""
    if schedule_data['staffing_gaps'] is None or schedule_data['forecast'] is None:
        app.logger.warning("Cannot generate visualization: staffing_gaps or forecast data is missing.")
        return None # Return None if data is missing
    
    plt.close('all') # Close any existing figures to prevent memory leaks
    
    days_to_plot = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    current_timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    
    # Define paths for image and HTML file within OUTPUTS_DIR
    # OUTPUTS_DIR is globally defined
    image_filename = f"staffing_plot_{current_timestamp}.png"
    html_filename = f"staffing_viz_{current_timestamp}.html" # As per task
    
    # Ensure OUTPUTS_DIR exists
    if not os.path.exists(OUTPUTS_DIR):
        try:
            os.makedirs(OUTPUTS_DIR, exist_ok=True)
            app.logger.info(f"Created missing OUTPUTS_DIR at: {OUTPUTS_DIR}")
        except OSError as e:
            app.logger.error(f"Failed to create OUTPUTS_DIR {OUTPUTS_DIR}: {e}", exc_info=True)
            return None # Cannot save files

    image_path = os.path.join(OUTPUTS_DIR, image_filename)
    html_path = os.path.join(OUTPUTS_DIR, html_filename)

    fig_label = f"staffing_figure_{current_timestamp}" # Unique label for the figure instance
    fig, axes = plt.subplots(len(days_to_plot), 1, figsize=(12, 14), num=fig_label) # Use unique num
    
    if len(days_to_plot) == 1: # Handle single subplot case
        axes = [axes]
        
    app.logger.info(f"Creating new visualization figure: {fig_label}, to be saved as {image_filename} and embedded in {html_filename}")
    
    try:
        for i, day in enumerate(days_to_plot):
            ax = axes[i]
            if day not in schedule_data['staffing_gaps'].columns:
                app.logger.warning(f"Day {day} not found in staffing_gaps columns. Skipping for plot.")
                ax.text(0.5, 0.5, f'{day}\nData not available', horizontalalignment='center', verticalalignment='center', transform=ax.transAxes)
                ax.set_xticks([])
                ax.set_yticks([])
                continue
            
            times_sr = schedule_data['staffing_gaps']['Time']
            gaps_sr = schedule_data['staffing_gaps'][day]
            
            staffing = []
            requirements = []
            
            for time_idx, time_val in enumerate(times_sr):
                req = 0
                # Ensure forecast data is valid and contains 'Day' and 'Time' columns
                if schedule_data['forecast'] is not None and \
                   'Day' in schedule_data['forecast'].columns and \
                   'Time' in schedule_data['forecast'].columns and \
                   'FTE' in schedule_data['forecast'].columns:
                    
                    req_rows = schedule_data['forecast'][
                        (schedule_data['forecast']['Day'] == day) &
                        (schedule_data['forecast']['Time'] == time_val)]
                else: # Fallback or log warning if forecast structure is unexpected
                    req_rows = pd.DataFrame() # Empty DataFrame
                    if schedule_data['forecast'] is None:
                        app.logger.debug(f"Forecast data is None for {day} {time_val}")
                    else:
                        app.logger.debug(f"Forecast data missing required columns for {day} {time_val}. Columns: {schedule_data['forecast'].columns}")


                if not req_rows.empty:
                    req = req_rows.iloc[0]['FTE']
                
                gap_val = gaps_sr.iloc[time_idx] if time_idx < len(gaps_sr) else 0
                staff_val = req + gap_val
                
                requirements.append(req)
                staffing.append(staff_val)
            
            ax.plot(range(len(times_sr)), requirements, 'b-', label='Required Staff')
            ax.plot(range(len(times_sr)), staffing, 'r-', label='Actual Staff')
            ax.fill_between(range(len(times_sr)), requirements, staffing,
                           where=[s > r for s, r in zip(staffing, requirements)],
                           color='lightgreen', alpha=0.5, label='Overstaffed')
            ax.fill_between(range(len(times_sr)), requirements, staffing,
                           where=[s < r for s, r in zip(staffing, requirements)],
                           color='lightcoral', alpha=0.5, label='Understaffed')
            
            ax.set_title(f'Staffing vs. Requirements - {day}')
            ax.set_xlabel('Time of Day')
            ax.set_ylabel('Number of Agents')
            ax.set_xticks(range(0, len(times_sr), 4))
            ax.set_xticklabels([times_sr.iloc[j] for j in range(0, len(times_sr), 4)], rotation=45, ha="right")
            ax.grid(True, alpha=0.3)
            ax.legend()
        
        plt.tight_layout(pad=3.0)
        
        plt.savefig(image_path, dpi=100, bbox_inches='tight')
        app.logger.info(f"Saved visualization plot to {image_path}")
    
    except Exception as e_plot:
        app.logger.error(f"Error during plot generation or saving image: {e_plot}", exc_info=True)
        plt.close(fig) # Ensure figure is closed on error
        return None # Return None on error
    finally:
        plt.close(fig) # Ensure figure is closed after saving or on error in try block

    # Generate HTML content embedding the image
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Staffing Visualization - {current_timestamp}</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            img {{ max-width: 100%; height: auto; border: 1px solid #ccc; }}
            h1 {{ text-align: center; }}
        </style>
    </head>
    <body>
        <h1>Staffing Visualization ({current_timestamp})</h1>
        <img src="{image_filename}" alt="Staffing Plot">
    </body>
    </html>
    """
    
    try:
        with open(html_path, 'w') as f_html:
            f_html.write(html_content)
        app.logger.info(f"Saved HTML visualization to {html_path}")
        # Return the path relative to project root, suitable for /outputs/ endpoint
        return os.path.join('outputs', html_filename)
    except Exception as e_save_html:
        app.logger.error(f"Failed to save HTML visualization to {html_path}: {e_save_html}", exc_info=True)
        return None

def deep_update(original, updates):
    """Recursively update a nested dictionary"""
    for key, value in updates.items():
        if key in original and isinstance(original[key], dict) and isinstance(value, dict):
            deep_update(original[key], value)
        else:
            original[key] = value


# Helper function for shoulder balance metric
def calculate_shoulder_balance_metric(gap_analysis_df, hours_of_operation_config):
    """
    Calculates the shoulder balance metric.
    Morning shoulder: 06:00-08:00 (intervals 06:00, 06:30, 07:00, 07:30)
    Evening shoulder: 20:00-22:00 (intervals 20:00, 20:30, 21:00, 21:30)
    """
    app.logger.debug("Calculating shoulder balance metric...")
    
    morning_shoulder_times = ["06:00", "06:30", "07:00", "07:30"]
    evening_shoulder_times = ["20:00", "20:30", "21:00", "21:30"]

    all_morning_gaps = []
    all_evening_gaps = []

    if not hours_of_operation_config or 'days' not in hours_of_operation_config:
        app.logger.warning("Hours of operation config is missing or invalid for shoulder balance. Returning None.")
        return None

    for day_name, day_config in hours_of_operation_config['days'].items():
        if day_config.get('is_operational', False):
            if day_name not in gap_analysis_df.columns:
                app.logger.warning(f"Day {day_name} not found in gap_analysis_df columns. Skipping for shoulder balance.")
                continue

            # Morning shoulder gaps for this operational day
            morning_gaps_today = gap_analysis_df[gap_analysis_df['Time'].isin(morning_shoulder_times)][day_name]
            all_morning_gaps.extend(morning_gaps_today.dropna().tolist()) # Ensure NaNs are dropped before extending
            
            # Evening shoulder gaps for this operational day
            evening_gaps_today = gap_analysis_df[gap_analysis_df['Time'].isin(evening_shoulder_times)][day_name]
            all_evening_gaps.extend(evening_gaps_today.dropna().tolist()) # Ensure NaNs are dropped

    # Use np.mean which handles empty lists by returning NaN, or calculate manually to return 0 for empty.
    avg_morning_gap = np.mean(all_morning_gaps) if all_morning_gaps else 0.0
    avg_evening_gap = np.mean(all_evening_gaps) if all_evening_gaps else 0.0
    
    # If np.mean returned NaN (e.g., list contained only NaNs after dropna, though unlikely here as gaps are numbers)
    if np.isnan(avg_morning_gap):
        avg_morning_gap = 0.0
    if np.isnan(avg_evening_gap):
        avg_evening_gap = 0.0
        
    app.logger.debug(f"Avg morning shoulder gap: {avg_morning_gap}, Avg evening shoulder gap: {avg_evening_gap}")

    # If both periods had no valid data points, the metric is 0.
    # If one period had data and the other didn't (avg is 0), the metric is the absolute avg of the period with data.
    shoulder_balance = abs(avg_morning_gap - avg_evening_gap)
    app.logger.info(f"Shoulder balance metric calculated: {shoulder_balance}")
    return shoulder_balance
def open_browser():
    """Open the browser after a short delay"""
    print("Waiting for server to start before opening browser...")
    for attempt in range(3):  # Try three times
        try:
            time.sleep(3)  # Give more time for the server to start
            print(f"Attempt {attempt+1}: Opening browser at http://127.0.0.1:5000")
            # Try to open in the default browser
            if webbrowser.open('http://127.0.0.1:5000'):
                print("Browser opened successfully")
                return
            else:
                print("Default browser failed to open, trying alternative methods...")
        except Exception as e:
            print(f"Error opening browser: {str(e)}")
    
    # If all attempts failed, try alternative methods
    try:
        print("Trying to open with system command...")
        if sys.platform.startswith('win'):
            os.system('start http://127.0.0.1:5000')
        elif sys.platform.startswith('darwin'):  # macOS
            os.system('open http://127.0.0.1:5000')
        else:  # Linux
            os.system('xdg-open http://127.0.0.1:5000')
    except Exception as e:
        print(f"Could not open browser: {str(e)}")
        print("Please manually open http://127.0.0.1:5000 in your browser")

# --- API Endpoints for Simulations ---

fixed_run_params = {
    'optimization.high_demand_period_weight': 0.5,
    'optimization.overnight_period_weight': 3.0,
    'optimization.low_demand_period_weight': 2.0,
    'shift_scoring.business_hours_boost': 1.2,
    'day_off_patterns.allow_split_day_offs': True,
    'day_off_patterns.allow_one_weekend_day': False
}
original_config_path = 'scheduling_config.json' # Define the original config path

def simulation_worker_thread_func():
    """
    Worker thread function to process simulation tasks from the SIMULATION_TASK_QUEUE.
    """
    worker_id = threading.get_ident()
    app.logger.info(f"Simulation worker thread {worker_id} started.")
    while True:
        task_details = None # Ensure task_details is defined for finally block
        sim_id_for_log = "unknown"
        try:
            task_details = SIMULATION_TASK_QUEUE.get() # Blocks until an item is available
            if task_details is None: # A None task is a sentinel to stop the worker
                app.logger.info(f"Simulation worker {worker_id} received sentinel. Exiting.")
                SIMULATION_TASK_QUEUE.task_done() # Crucial for sentinel
                break

            # Unpack the task details
            # Expected: (run_specific_id, individual_params_for_run, original_config_path)
            run_specific_id, params_for_run, original_config_path_for_task = task_details
            sim_id_for_log = run_specific_id # For logging in case of error during run_simulation_in_background
            
            app.logger.info(f"Worker {worker_id}: Dequeued task for simulation_id: {run_specific_id}. Params: {params_for_run}")

            # Call the existing function to run the simulation
            # This function handles its own DB updates for 'running', 'completed', 'error', 'stopped'
            run_simulation_in_background(run_specific_id, params_for_run, original_config_path_for_task)
            
            app.logger.info(f"Worker {worker_id}: Finished processing task for simulation_id: {run_specific_id}.")

        except Exception as e_worker:
            # This catches errors in the worker loop itself (e.g., unpacking task_details)
            # Errors within run_simulation_in_background are handled internally by that function.
            app.logger.error(f"Simulation worker {worker_id}: Error processing task for sim_id '{sim_id_for_log}': {e_worker}", exc_info=True)
            # If an error occurs here, the simulation status in DB might remain 'pending' or 'running'
            # if run_simulation_in_background didn't get to update it.
            # Consider if a DB update to 'error' is needed here for tasks that fail before run_simulation_in_background starts.
            # For now, run_simulation_in_background is expected to handle its own DB state.
        finally:
            if task_details is not None: # Ensure task_done is called only if a task was retrieved (not for sentinel if it errors before task_done)
                SIMULATION_TASK_QUEUE.task_done() # Signal that this task is complete
                app.logger.debug(f"Worker {worker_id}: Called task_done() for simulation_id: {sim_id_for_log}.")
def run_simulation_in_background(simulation_id, params_for_run, original_config_path_thread):
    """
    Runs the simulation in a background thread and updates the database.
    """
    global SIMULATION_STOP_FLAGS, active_simulation_threads
    SIMULATION_STOP_FLAGS[simulation_id] = False # Initialize stop flag for this simulation
    app.logger.info(f"Background thread started for simulation_id: {simulation_id}. Stop flag set to False.")
    conn_thread = None
    temp_config_path = None # Initialize to ensure it's defined for finally block

    try:
        # conn_thread = get_db_connection() # Connection will be handled by the writer thread
        # cursor_thread = conn_thread.cursor() # Cursor will be handled by the writer thread

        # Update status to "running" via queue
        DB_WRITE_QUEUE.put({
            'type': 'UPDATE_STATUS',
            'data': {
                'sim_id': simulation_id,
                'status': 'running',
                # end_time is not set here, writer thread will handle it or use its default (None for running)
            }
        })
        app.logger.info(f"[{simulation_id}] Queued UPDATE_STATUS to 'running'.")

        app.logger.info(f"[{simulation_id}] Updating config from params...")
        temp_config_path = update_config_from_params(
            original_config_path_thread,
            params_for_run, # Use the passed params for the run
            simulation_id
        )
        app.logger.info(f"[{simulation_id}] Config updated, temp_config_path: {temp_config_path}")
        with open(temp_config_path, 'r') as f_config:
            config_data_loaded = json.load(f_config)
        app.logger.info(f"[{simulation_id}] Loaded config data from {temp_config_path}")

        # Check for stop signal BEFORE running the core logic
        if SIMULATION_STOP_FLAGS.get(simulation_id):
            app.logger.info(f"[{simulation_id}] Stop signal received before starting optimization core. Halting.")
            DB_WRITE_QUEUE.put({
                'type': 'UPDATE_STATUS',
                'data': {
                    'sim_id': simulation_id,
                    'status': 'stopped',
                    'error_message': "Simulation stopped by user before core execution.",
                    'end_time': datetime.now().isoformat()
                }
            })
            # Clean up temp_config_path will be handled in finally
            return

        app.logger.info(f"[{simulation_id}] Running optimization core...")
        default_forecast_file = 'idp_forecast_with_day.csv'
        # default_account_fte_file = 'account_fte.csv' # Not directly used by run_optimization_core
        # default_team_restrictions_file = 'team_restrictions.csv' # Not directly used by run_optimization_core
        # default_start_times_file = 'start_times.csv' # Not directly used by run_optimization_core

        if not os.path.exists(default_forecast_file):
            error_msg = f"Forecast file {default_forecast_file} not found."
            app.logger.error(f"[{simulation_id}] {error_msg}")
            DB_WRITE_QUEUE.put({
                'type': 'UPDATE_STATUS',
                'data': {
                    'sim_id': simulation_id,
                    'status': 'error',
                    'error_message': error_msg,
                    'end_time': datetime.now().isoformat()
                }
            })
            return

        try:
            forecast_check_df = pd.read_csv(default_forecast_file)
            if 'Day' not in forecast_check_df.columns:
                app.logger.info(f"[{simulation_id}] 'Day' column not found in {default_forecast_file}. Attempting to add it.")
                from fix_day_column import add_day_column
                fixed_forecast_df = add_day_column(forecast_check_df.copy())
                fixed_forecast_df.to_csv(default_forecast_file, index=False)
                app.logger.info(f"[{simulation_id}] Successfully added 'Day' column to {default_forecast_file}.")
        except Exception as e_fix_day:
            error_msg = f"Error processing 'Day' column: {str(e_fix_day)}"
            app.logger.error(f"[{simulation_id}] {error_msg}")
            DB_WRITE_QUEUE.put({
                'type': 'UPDATE_STATUS',
                'data': {
                    'sim_id': simulation_id,
                    'status': 'error',
                    'error_message': error_msg,
                    'end_time': datetime.now().isoformat()
                }
            })
            return

        optimization_results = run_optimization_core(
            config_data=config_data_loaded,
            simulation_id=simulation_id,  # Pass simulation_id
            stop_flags_ref=SIMULATION_STOP_FLAGS # Pass the stop flags dictionary
        )
        
        output_schedule_file = None
        output_gap_file = None
        output_metrics_file = None
        output_html_file = None
        error_message_from_core = None

        if len(optimization_results) == 5: # Error case
            output_schedule_file, output_gap_file, output_metrics_file, output_html_file, error_message_from_core = optimization_results
        elif len(optimization_results) == 4: # Success case
            output_schedule_file, output_gap_file, output_metrics_file, output_html_file = optimization_results
        else: # Should not happen based on current run_optimization_core definition
            error_message_from_core = "Unexpected number of return values from run_optimization_core."
            app.logger.error(f"[{simulation_id}] {error_message_from_core}")
            # Ensure all file paths are None
            output_schedule_file, output_gap_file, output_metrics_file, output_html_file = None, None, None, None


        if output_schedule_file is None or error_message_from_core: # Check if the first critical file is None or if an error message was returned
            final_error_message = error_message_from_core if error_message_from_core else "Optimization core logic failed. Check logs."
            app.logger.error(f"[{simulation_id}] Optimization failed: {final_error_message}")
            # Check if the failure was due to a stop request
            current_status_for_db = "error"
            if SIMULATION_STOP_FLAGS.get(simulation_id):
                final_error_message = "Simulation stopped by user during core execution."
                current_status_for_db = "stopped"
                app.logger.info(f"[{simulation_id}] Optimization was stopped by user flag during core execution.")
            
            DB_WRITE_QUEUE.put({
                'type': 'UPDATE_STATUS',
                'data': {
                    'sim_id': simulation_id,
                    'status': current_status_for_db,
                    'error_message': final_error_message,
                    'end_time': datetime.now().isoformat()
                }
            })
            # temp_config_path cleanup handled in finally
            return # Stop further processing

        app.logger.info(f"[{simulation_id}] Optimization core completed. Schedule: {output_schedule_file}, Gap: {output_gap_file}, Metrics: {output_metrics_file}, HTML: {output_html_file}")

        # Check if simulation was stopped right after core logic but before DB update
        if SIMULATION_STOP_FLAGS.get(simulation_id):
            app.logger.info(f"[{simulation_id}] Stop signal detected after optimization core completion. Marking as stopped.")
            DB_WRITE_QUEUE.put({
                'type': 'SAVE_RESULTS', # SAVE_RESULTS can also handle status updates
                'data': {
                    'sim_id': simulation_id,
                    'status': 'stopped',
                    'results_payload': {
                        'schedule_path': output_schedule_file,
                        'gap_path': output_gap_file,
                        'metrics_path': output_metrics_file,
                        'html_path': output_html_file
                    },
                    'score': None, # Score might not be calculated if stopped
                    'error_message': "Simulation stopped by user after core execution." # Add error message here
                }
            })
            # temp_config_path cleanup handled in finally
            return

        # Add shoulder balance metric to the metrics file
        if output_gap_file and os.path.exists(output_gap_file) and \
           temp_config_path and os.path.exists(temp_config_path) and \
           output_metrics_file and os.path.exists(output_metrics_file):
            try:
                app.logger.info(f"[{simulation_id}] Attempting to calculate and add shoulder balance metric.")
                gap_df_for_shoulder = pd.read_csv(output_gap_file)
                
                sim_config_data_for_shoulder = {}
                with open(temp_config_path, 'r') as f_cfg_shoulder:
                    sim_config_data_for_shoulder = json.load(f_cfg_shoulder)
                hoop_config_for_shoulder = sim_config_data_for_shoulder.get('hours_of_operation')

                if hoop_config_for_shoulder:
                    shoulder_balance_metric_value = calculate_shoulder_balance_metric(gap_df_for_shoulder, hoop_config_for_shoulder)
                    
                    if shoulder_balance_metric_value is not None:
                        app.logger.info(f"[{simulation_id}] Calculated shoulder_balance_metric: {shoulder_balance_metric_value}")

                        metrics_data_existing_shoulder = {}
                        with open(output_metrics_file, 'r') as f_metrics_read_shoulder:
                            metrics_data_existing_shoulder = json.load(f_metrics_read_shoulder)
                        
                        metrics_data_existing_shoulder['shoulder_balance_metric'] = shoulder_balance_metric_value
                        
                        with open(output_metrics_file, 'w') as f_metrics_write_shoulder:
                            json.dump(metrics_data_existing_shoulder, f_metrics_write_shoulder, indent=4)
                        app.logger.info(f"[{simulation_id}] Added shoulder_balance_metric to {output_metrics_file}")
                    else:
                        app.logger.warning(f"[{simulation_id}] Shoulder balance metric calculation returned None. Not adding to metrics file.")
                else:
                    app.logger.warning(f"[{simulation_id}] Hours of operation config not found in {temp_config_path} for shoulder metric. Skipping.")

            except Exception as e_shoulder_metric:
                app.logger.error(f"[{simulation_id}] Error during shoulder balance metric processing: {e_shoulder_metric}", exc_info=True)
        else:
            app.logger.warning(f"[{simulation_id}] Skipping shoulder balance metric calculation: one or more required files/paths missing "
                               f"(gap_file: '{output_gap_file}' exists: {os.path.exists(output_gap_file) if output_gap_file else False}, "
                               f"temp_config: '{temp_config_path}' exists: {os.path.exists(temp_config_path) if temp_config_path else False}, "
                               f"metrics_file: '{output_metrics_file}' exists: {os.path.exists(output_metrics_file) if output_metrics_file else False}).")

        calculated_score = 0.0  # Default score to 0.0
        metrics_data_content = {} # To hold metrics content or error info

        if error_message_from_core or not output_metrics_file:
            app.logger.warning(f"[{simulation_id}] Metrics file not generated due to core error or missing path. Error: {error_message_from_core}. Path: {output_metrics_file}. Score set to 0.")
            metrics_data_content = {'error': 'Failed to generate metrics file', 'details': error_message_from_core if error_message_from_core else 'Metrics file not generated by core process.'}
            # calculated_score remains 0.0
        elif output_metrics_file and os.path.exists(output_metrics_file):
            try:
                with open(output_metrics_file, 'r') as f_metrics:
                    metrics_data_content = json.load(f_metrics)
                coverage_ratio = metrics_data_content.get('coverage_ratio', 0)
                understaffed_count = metrics_data_content.get('understaffed_count', 0)
                # Ensure score is float
                calculated_score = float((coverage_ratio * 100) - (understaffed_count * 10))
                app.logger.info(f"[{simulation_id}] Calculated score: {calculated_score}")
            except Exception as e_score_calc:
                app.logger.error(f"[{simulation_id}] Error calculating score from metrics file {output_metrics_file}: {e_score_calc}")
                metrics_data_content = {'error': f'Failed to calculate score from metrics: {str(e_score_calc)}', 'path': output_metrics_file}
                calculated_score = 0.0 # Default to 0.0 on error calculating score
        else:
            # This case implies output_metrics_file was a path, but the file doesn't exist
            app.logger.warning(f"[{simulation_id}] Metrics file path specified ({output_metrics_file}) but file not found. Score set to 0.")
            metrics_data_content = {'error': 'Metrics file path specified but not found.', 'path': output_metrics_file}
            # calculated_score remains 0.0

        DB_WRITE_QUEUE.put({
            'type': 'SAVE_RESULTS',
            'data': {
                'sim_id': simulation_id,
                'status': 'completed',
                'results_payload': {
                    'schedule_path': output_schedule_file,
                    'gap_path': output_gap_file,
                    'metrics_path': output_metrics_file,
                    'html_path': output_html_file
                },
                'score': calculated_score
            }
        })
        app.logger.info(f"[{simulation_id}] Queued SAVE_RESULTS with score {calculated_score}.")

    except Exception as e_thread:
        error_msg_thread = str(e_thread)
        app.logger.error(f"Error in background simulation thread {simulation_id}: {error_msg_thread}", exc_info=True)
        final_status_on_exception = "error"
        if SIMULATION_STOP_FLAGS.get(simulation_id): # If an error occurred but it was due to a stop
            error_msg_thread = "Simulation stopped by user, leading to exception."
            final_status_on_exception = "stopped"
        
        # Queue the error status update
        DB_WRITE_QUEUE.put({
            'type': 'UPDATE_STATUS',
            'data': {
                'sim_id': simulation_id,
                'status': final_status_on_exception,
                'error_message': error_msg_thread,
                'end_time': datetime.now().isoformat()
            }
        })
        app.logger.info(f"[{simulation_id}] Queued UPDATE_STATUS to '{final_status_on_exception}' due to exception in thread.")

        # if conn_thread: # Connection is no longer managed directly here.
            # try:
            #     # Don't try to write to DB directly in exception handler of worker thread
            #     # The main error is already logged. If this was due to stop, it's handled.
            #     # If it's another error, the status might remain 'running' or 'pending' if queue item wasn't processed.
            #     # The queue itself is robust.
            #      app.logger.error(f"[{simulation_id}] DB not updated directly in exception handler to avoid further issues. Main error: {error_msg_thread}")
            # except Exception as e_db_update_error: # This catch is for the conn_thread.cursor() or execute()
            #      app.logger.error(f"[{simulation_id}] Failed to update DB on error (within exception block): {e_db_update_error}")
    finally:
        if temp_config_path and os.path.exists(temp_config_path):
            try:
                os.remove(temp_config_path)
                app.logger.info(f"[{simulation_id}] Cleaned up temporary config file: {temp_config_path}")
            except Exception as e_cleanup:
                app.logger.error(f"[{simulation_id}] Error cleaning up temp config {temp_config_path}: {e_cleanup}")
        # if conn_thread: # Connection is no longer managed directly here.
        #     conn_thread.close()
        # active_simulation_threads is no longer managed by individual simulation threads
        # if simulation_id in active_simulation_threads:
        #     del active_simulation_threads[simulation_id]
        #     app.logger.info(f"[{simulation_id}] Removed from active_simulation_threads.")
        app.logger.info(f"Background thread finished for simulation_id: {simulation_id}")


@app.route('/api/simulations', methods=['POST'])
def start_simulation_endpoint(): # Renamed for clarity
    request_data = request.json
    search_strategy = request_data.get('search_strategy', 'manual') # "grid", "random", "manual"
    num_combinations_random = request_data.get('num_combinations') # For random search
    
    # These are the *options* for hyperparameters from the frontend
    # e.g., {'user_defined_high_demand_period_weight_options': [0.3, 0.5, 0.7], ...}
    hyperparameter_options = request_data.get('params', {})

    app.logger.info(f"Received /api/simulations POST. Strategy: {search_strategy}, Num Combinations (Random): {num_combinations_random}")
    app.logger.info(f"Hyperparameter options received: {hyperparameter_options}")

    parameter_sets_for_runs = []

    if search_strategy == "manual":
        # For manual, we expect the frontend to send specific single values,
        # or we take the first from options if lists are sent.
        # The task states: "existing logic to create a single set of params_for_run
        # (by taking the first option or a specific selection) can be used."
        # Let's assume `hyperparameter_options` for manual search contains single values selected by user,
        # or if lists are provided, we take the first.
        
        manual_params = {}
        for param_name, options_list in hyperparameter_options.items():
            if isinstance(options_list, list) and options_list:
                manual_params[param_name.replace('_options', '')] = options_list[0] # Take first option
            elif not isinstance(options_list, list): # Assume it's a direct value
                 manual_params[param_name.replace('_options', '')] = options_list
            # If list is empty, param is skipped or default from config will be used by update_config_from_params

        # The `params_for_run` for `run_simulation_in_background` expects keys like
        # 'optimization.high_demand_period_weight', not 'user_defined_high_demand_period_weight'.
        # We need to map them. For now, let's assume the frontend sends keys that directly map
        # or that `fixed_run_params` structure is what `run_simulation_in_background` expects.
        # The task says: "params_for_run = fixed_run_params" for the old logic.
        # For simplicity, if manual, we'll use the first value of each option to construct a single param set.
        # This needs careful handling of how frontend sends "manual" params.
        # For now, let's assume `hyperparameter_options` for manual contains the *actual selected values*
        # directly usable by `update_config_from_params`.
        # Example: {'optimization.high_demand_period_weight': 0.5, ...}
        
        # Re-evaluating: The original `params_for_run` was `fixed_run_params`.
        # If "manual", the frontend should send the *actual parameters* to use, not options.
        # Let's assume `hyperparameter_options` for "manual" IS the single set of params.
        if hyperparameter_options: # If params are provided for manual run
             parameter_sets_for_runs.append(hyperparameter_options)
        else: # Fallback if no params provided for manual (e.g. run with base config)
             parameter_sets_for_runs.append({}) # Run with default config values
        app.logger.info(f"Manual search: using parameter set: {parameter_sets_for_runs[0]}")

    elif search_strategy in ["grid", "random"]:
        # Map frontend option keys (e.g., 'user_defined_high_demand_period_weight_options')
        # to the keys expected by `generate_parameter_combinations` and later by `update_config_from_params`
        # (e.g., 'optimization.high_demand_period_weight').
        
        # This mapping is crucial. Example:
        # 'user_defined_high_demand_period_weight_options' -> 'optimization.high_demand_period_weight'
        # 'user_defined_overnight_period_weight_options' -> 'optimization.overnight_period_weight'
        # 'user_defined_low_demand_period_weight_options' -> 'optimization.low_demand_period_weight'
        # 'user_defined_business_hours_boost_options' -> 'shift_scoring.business_hours_boost'
        # 'user_defined_allow_split_day_offs_options' -> 'day_off_patterns.allow_split_day_offs'
        # 'user_defined_allow_one_weekend_day_options' -> 'day_off_patterns.allow_one_weekend_day'
        # 'user_defined_split_day_offs_percentage_options' -> 'day_off_patterns.split_day_offs_percentage'
        # 'user_defined_one_weekend_day_percentage_options' -> 'day_off_patterns.one_weekend_day_percentage'

        param_options_for_generator = {}
        key_map = {
            'user_defined_high_demand_period_weight_options': 'optimization.high_demand_period_weight',
            'user_defined_overnight_period_weight_options': 'optimization.overnight_period_weight',
            'user_defined_low_demand_period_weight_options': 'optimization.low_demand_period_weight',
            'user_defined_business_hours_boost_options': 'shift_scoring.business_hours_boost',
            'user_defined_allow_split_day_offs_options': 'day_off_patterns.allow_split_day_offs',
            'user_defined_allow_one_weekend_day_options': 'day_off_patterns.allow_one_weekend_day',
            'user_defined_split_day_offs_percentage_options': 'day_off_patterns.split_day_offs_percentage',
            'user_defined_one_weekend_day_percentage_options': 'day_off_patterns.one_weekend_day_percentage'
        }

        for fe_key, options_list in hyperparameter_options.items():
            if fe_key in key_map:
                actual_param_key = key_map[fe_key]
                # Ensure options_list is indeed a list and non-empty for meaningful combinations
                if isinstance(options_list, list) and options_list:
                    param_options_for_generator[actual_param_key] = options_list
                elif not options_list:
                     app.logger.warning(f"Empty options list for {fe_key}, skipping this parameter for combination generation.")
            else:
                app.logger.warning(f"Unmapped frontend parameter key: {fe_key}. It will not be used in combinations.")

        if not param_options_for_generator:
            app.logger.error("No valid parameter options found for grid/random search after mapping.")
            return jsonify({'status': 'error', 'message': 'No valid parameter options for search.'}), 400

        app.logger.info(f"Parameter options for generator ({search_strategy}): {param_options_for_generator}")
        
        parameter_sets_for_runs = generate_parameter_combinations(
            param_options_for_generator,
            search_strategy,
            num_combinations=int(num_combinations_random) if num_combinations_random is not None else None
        )
        app.logger.info(f"Generated {len(parameter_sets_for_runs)} parameter sets for {search_strategy} search.")

    else:
        app.logger.error(f"Unknown search_strategy: {search_strategy}")
        return jsonify({'status': 'error', 'message': f'Unknown search strategy: {search_strategy}'}), 400

    if not parameter_sets_for_runs:
        app.logger.warning(f"No parameter sets generated for strategy {search_strategy}. Nothing to run.")
        return jsonify({'status': 'warning', 'message': 'No parameter combinations generated. Nothing to run.'}), 200

    simulation_ids_created = []
    batch_simulation_id = uuid.uuid4().hex # An ID for the overall search task/batch

    # conn = None # Connection will be handled by the writer thread
    try:
        # conn = get_db_connection() # Connection will be handled by the writer thread
        # cursor = conn.cursor() # Cursor will be handled by the writer thread

        for i, individual_params_for_run in enumerate(parameter_sets_for_runs):
            run_specific_id = f"{batch_simulation_id}_{i}" # Unique ID for each run in the batch
            simulation_ids_created.append(run_specific_id)
            
            start_time_iso = datetime.now().isoformat()
            
            # Store the specific parameters for this run, plus context about the batch/strategy
            parameters_to_store_for_db = {
                "batch_id": batch_simulation_id,
                "run_index_in_batch": i,
                "search_strategy_for_batch": search_strategy,
                "total_combinations_in_batch": len(parameter_sets_for_runs),
                "original_request_options": hyperparameter_options, # Store the initial options from request
                "actual_params_for_this_run": individual_params_for_run
            }
            if search_strategy == "random" and num_combinations_random is not None:
                parameters_to_store_for_db["requested_num_combinations_for_random"] = num_combinations_random

            parameters_json = json.dumps(parameters_to_store_for_db)

            # Put initial record insertion onto the queue
            DB_WRITE_QUEUE.put({
                'type': 'INSERT_SIMULATION',
                'data': {
                    'id': run_specific_id,
                    'parameters': parameters_json,
                    'status': 'pending',
                    'start_time': start_time_iso
                }
            })
            app.logger.info(f"[{run_specific_id}] Queued INSERT_SIMULATION for initial DB record (part of batch {batch_simulation_id}).")

            # Create a task tuple and enqueue it
            simulation_task = (run_specific_id, individual_params_for_run, original_config_path)
            SIMULATION_TASK_QUEUE.put(simulation_task)
            app.logger.info(f"[{run_specific_id}] Task enqueued into SIMULATION_TASK_QUEUE. Task: {simulation_task}")
        
        # conn.commit() # Commit is handled by the writer thread for each operation
        app.logger.info(f"Successfully launched {len(simulation_ids_created)} simulation threads for batch {batch_simulation_id}. DB operations queued.")

        return jsonify({
            'batch_simulation_id': batch_simulation_id,
            'simulation_ids': simulation_ids_created,
            'num_simulations_started': len(simulation_ids_created),
            'status': 'batch_pending'
        }), 202

    except Exception as e:
        error_msg_main = str(e)
        app.logger.error(f"Error in /api/simulations (batch {batch_simulation_id}): {error_msg_main}", exc_info=True)
        # Attempt to mark any created DB entries as error if possible - this is difficult with the queue.
        # The primary action is to log the batch error. Simulations already queued will proceed.
        # if conn and simulation_ids_created: # conn is not managed here anymore
            # try:
                # cursor = conn.cursor()
                # for sim_id_error in simulation_ids_created:
                    # Batch error occurred, individual simulation records might be in 'pending' via queue.
                    # It's complex to retroactively mark them as 'error' here without direct DB access
                    # and risking further issues. The individual threads might still process their initial insert.
                    # Logging the batch error is the primary action here.
                    # The queue will process what it has. If threads fail, they'll log their own errors.
                    # app.logger.warning(f"[Batch {batch_simulation_id}] Main batch error occurred. Individual simulation statuses will depend on queue processing and thread execution.")
            # except Exception as e_db_update_error_main:
            #      app.logger.error(f"[Batch {batch_simulation_id}] Further error during error handling for batch: {e_db_update_error_main}")
        return jsonify({'batch_simulation_id': batch_simulation_id, 'status': 'batch_error', 'message': error_msg_main}), 500
    finally:
        # if conn: # conn is not managed here anymore
            # conn.close()
        pass # No connection to close here

@app.route('/api/simulations/<simulation_id>/status', methods=['GET'])
def get_simulation_status(simulation_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM simulations WHERE id = ?", (simulation_id,))
        simulation_row = cursor.fetchone()

        if not simulation_row:
            return jsonify({'error': 'Simulation not found'}), 404
        
        # Convert row to dict
        simulation_info = dict(simulation_row)
        
        # Parse parameters back to dict if needed, or keep as string
        # For this response, keeping as string is fine as per original structure
        # If it needs to be a dict: simulation_info['parameters'] = json.loads(simulation_info['parameters'])

        response_data = {
            'simulation_id': simulation_info['id'],
            'status': simulation_info['status'],
            'start_time': simulation_info['start_time'],
            'end_time': simulation_info['end_time'],
            'parameters': json.loads(simulation_info['parameters']) if simulation_info['parameters'] else None, # Parse for consistency
            'result_schedule_path': simulation_info.get('result_schedule_path'),
            'result_gap_path': simulation_info.get('result_gap_path'),
            'result_metrics_path': simulation_info.get('result_metrics_path'),
            'result_html_path': simulation_info.get('result_html_path'),
            'error_message': simulation_info.get('error_message'),
            'score': simulation_info.get('score')
        }
        
        # Clean up None values for cleaner JSON response
        response_data = {k: v for k, v in response_data.items() if v is not None or k == 'score'} # Keep score even if None
            
        return jsonify(response_data)
    except Exception as e:
        app.logger.error(f"Error fetching status for simulation {simulation_id}: {str(e)}", exc_info=True)
        return jsonify({'error': f'Error fetching status: {str(e)}'}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/simulations', methods=['GET'])
def get_all_simulations():
    """Retrieves all simulation records from the database."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM simulations ORDER BY start_time DESC")
        simulations_rows = cursor.fetchall()

        simulations_list = []
        for row in simulations_rows:
            sim_dict = dict(row)
            
            # Attempt to load coverage_ratio from metrics file
            sim_dict['coverage_ratio'] = None # Default to None
            result_metrics_path = sim_dict.get('result_metrics_path')
            
            if result_metrics_path and isinstance(result_metrics_path, str): # Ensure it's a string path
                if os.path.exists(result_metrics_path):
                    try:
                        with open(result_metrics_path, 'r') as metrics_file:
                            metrics_data = json.load(metrics_file)
                        if 'coverage_ratio' in metrics_data:
                            sim_dict['coverage_ratio'] = metrics_data['coverage_ratio']
                        else:
                            app.logger.warning(f"Key 'coverage_ratio' not found in metrics file: {result_metrics_path} for sim_id: {sim_dict.get('id')}")
                    except json.JSONDecodeError:
                        app.logger.error(f"JSONDecodeError reading metrics file: {result_metrics_path} for sim_id: {sim_dict.get('id')}", exc_info=True)
                    except IOError:
                        app.logger.error(f"IOError reading metrics file: {result_metrics_path} for sim_id: {sim_dict.get('id')}", exc_info=True)
                    except Exception as e_metrics:
                        app.logger.error(f"Unexpected error reading metrics file {result_metrics_path} for sim_id: {sim_dict.get('id')}: {e_metrics}", exc_info=True)
                else:
                    app.logger.warning(f"Metrics file not found at path: {result_metrics_path} for sim_id: {sim_dict.get('id')}")
            elif result_metrics_path: # Path exists but is not a string (e.g. None or other type)
                 app.logger.warning(f"result_metrics_path is not a valid string path: {result_metrics_path} for sim_id: {sim_dict.get('id')}")
            # else: result_metrics_path is None or empty, coverage_ratio remains None

            if sim_dict.get('parameters'):
                try:
                    sim_dict['parameters'] = json.loads(sim_dict['parameters'])
                except json.JSONDecodeError:
                    app.logger.warning(f"Could not parse parameters for simulation {sim_dict['id']}: {sim_dict['parameters']}")
                    # Keep as string if parsing fails
            simulations_list.append(sim_dict)
            
        return jsonify(simulations_list)
    except Exception as e:
        app.logger.error(f"Error fetching all simulations: {str(e)}", exc_info=True)
        return jsonify({'error': f'Error fetching simulations: {str(e)}'}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/simulations/<simulation_id>/results', methods=['GET'])
def get_simulation_results(simulation_id):
    """Retrieves the results for a completed simulation."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Fetch parameters, result_metrics_path, and score as well
        cursor.execute("SELECT id, status, parameters, result_schedule_path, result_gap_path, result_metrics_path, result_html_path, score FROM simulations WHERE id = ?", (simulation_id,))
        simulation_row = cursor.fetchone()

        if not simulation_row:
            return jsonify({'error': 'Simulation not found'}), 404

        simulation_info = dict(simulation_row)
        parsed_parameters = {}
        metrics_data = {}

        if simulation_info['status'] == 'completed':
            # Parse parameters
            if simulation_info.get('parameters'):
                try:
                    parsed_parameters = json.loads(simulation_info['parameters'])
                except json.JSONDecodeError as e_params:
                    app.logger.error(f"Error parsing parameters for simulation {simulation_id}: {e_params}")
                    parsed_parameters = {"error": "Failed to parse parameters JSON"}
            
            # Read and parse metrics file
            metrics_file_path = simulation_info.get('result_metrics_path')
            if metrics_file_path and os.path.exists(metrics_file_path):
                try:
                    with open(metrics_file_path, 'r') as f_metrics:
                        metrics_data = json.load(f_metrics)
                except json.JSONDecodeError as e_metrics_json:
                    app.logger.error(f"Error parsing metrics JSON from {metrics_file_path} for simulation {simulation_id}: {e_metrics_json}")
                    metrics_data = {"error": f"Failed to parse metrics JSON from {os.path.basename(metrics_file_path)}"}
                except IOError as e_metrics_io:
                    app.logger.error(f"Error reading metrics file {metrics_file_path} for simulation {simulation_id}: {e_metrics_io}")
                    metrics_data = {"error": f"Failed to read metrics file {os.path.basename(metrics_file_path)}"}
                except Exception as e_metrics_generic:
                    app.logger.error(f"Unexpected error processing metrics file {metrics_file_path} for simulation {simulation_id}: {e_metrics_generic}")
                    metrics_data = {"error": f"Unexpected error processing metrics file {os.path.basename(metrics_file_path)}"}
            elif metrics_file_path:
                app.logger.warning(f"Metrics file path specified but not found: {metrics_file_path} for simulation {simulation_id}")
                metrics_data = {"error": f"Metrics file not found: {os.path.basename(metrics_file_path)}"}
            else:
                metrics_data = {"info": "No metrics file path specified"}

            results = {
                'simulation_id': simulation_info['id'],
                'status': simulation_info['status'],
                'result_schedule_path': simulation_info.get('result_schedule_path'),
                'result_gap_path': simulation_info.get('result_gap_path'),
                'result_metrics_path': simulation_info.get('result_metrics_path'),
                'result_html_path': simulation_info.get('result_html_path'),
                'parameters': parsed_parameters,
                'metrics': metrics_data,
                'score': simulation_info.get('score')
            }
            # Clean up None values for cleaner JSON response (excluding parameters and metrics which might be empty dicts, and score)
            results = {k: v for k, v in results.items() if v is not None or k in ['parameters', 'metrics', 'score']}
            return jsonify(results)
        elif simulation_info['status'] in ['pending', 'running', 'stopping_requested']:
            return jsonify({'simulation_id': simulation_id, 'status': simulation_info['status'], 'message': 'Simulation results are not yet available.'}), 202
        else: # error, cancelled, etc.
            # Attempt to parse parameters even for error states if available
            if simulation_info.get('parameters'):
                try:
                    parsed_parameters = json.loads(simulation_info['parameters'])
                except json.JSONDecodeError:
                    parsed_parameters = {"error": "Failed to parse parameters JSON"}
            
            error_response = {
                'simulation_id': simulation_id,
                'status': simulation_info['status'],
                'message': 'Simulation did not complete successfully or was cancelled.',
                'parameters': parsed_parameters # Include parameters if available
            }
            if simulation_info.get('error_message'):
                 error_response['error_details'] = simulation_info['error_message']

            return jsonify(error_response), 400

    except Exception as e:
        app.logger.error(f"Error fetching results for simulation {simulation_id}: {str(e)}", exc_info=True)
        return jsonify({'error': f'Error fetching simulation results: {str(e)}'}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/simulations/<simulation_id>/stop', methods=['POST'])
def stop_simulation(simulation_id):
    """Requests to stop an ongoing simulation by updating its status in the database."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT status FROM simulations WHERE id = ?", (simulation_id,))
        simulation_row = cursor.fetchone()

        if not simulation_row:
            return jsonify({'error': 'Simulation not found'}), 404

        current_status = simulation_row['status']
        
        if current_status not in ['pending', 'running']:
            return jsonify({'simulation_id': simulation_id, 'status': current_status, 'message': f'Simulation is not in a stoppable state (current: {current_status}).'}), 400

        # The stop_simulation endpoint should primarily set the SIMULATION_STOP_FLAGS[simulation_id] = True.
        # The background thread (run_simulation_in_background) will check this flag and update its own DB status.
        # This endpoint can also queue an immediate status update to 'stopping_requested' if desired,
        # but the flag is the primary mechanism for the thread to stop itself cleanly.

        SIMULATION_STOP_FLAGS[simulation_id] = True
        app.logger.info(f"Stop flag set for simulation {simulation_id}.")

        # Optionally, also queue a status update to 'stopping_requested' for immediate feedback
        # This might be redundant if the thread updates quickly, but provides a clear signal.
        new_status = "stopping_requested" # Or "stopped" if we want the flag to be the sole decider for the thread
        DB_WRITE_QUEUE.put({
            'type': 'UPDATE_STATUS',
            'data': {
                'sim_id': simulation_id,
                'status': new_status, # Could be 'stopped' directly
                'error_message': 'Simulation stop requested by user.',
                'end_time': datetime.now().isoformat()
            }
        })
        app.logger.info(f"Queued UPDATE_STATUS to '{new_status}' for simulation {simulation_id} due to stop request.")
        
        return jsonify({'simulation_id': simulation_id, 'status': new_status, 'message': 'Stop flag set and status update queued.'}), 200
    except Exception as e:
        app.logger.error(f"Error stopping simulation {simulation_id}: {str(e)}", exc_info=True)
        return jsonify({'error': f'Error stopping simulation: {str(e)}'}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/simulations/stop_all', methods=['POST'])
def stop_all_simulations():
    """
    Signals all active (running or pending in DB) simulations to stop.
    Sets their SIMULATION_STOP_FLAGS to True and updates DB status to 'stopped'.
    """
    global SIMULATION_STOP_FLAGS, SIMULATION_TASK_QUEUE
    app.logger.info("Received request to stop all simulations.")
    
    sim_ids_to_mark_stopped_in_db = set()
    tasks_processed_from_queue_count = 0
    db_sims_found_count = 0

    try:
        # 1. Process tasks currently in SIMULATION_TASK_QUEUE
        # These tasks haven't been picked by a worker yet.
        # We'll set their stop flags and mark their DB entries to be updated to 'stopped'.
        temp_queued_tasks = []
        while not SIMULATION_TASK_QUEUE.empty():
            try:
                task = SIMULATION_TASK_QUEUE.get_nowait()
                temp_queued_tasks.append(task)
            except queue.Empty:
                break
        
        for task_details in temp_queued_tasks:
            if task_details: # Should always be true if it came from queue
                run_specific_id, _, _ = task_details
                SIMULATION_STOP_FLAGS[run_specific_id] = True
                sim_ids_to_mark_stopped_in_db.add(run_specific_id)
                tasks_processed_from_queue_count +=1
                app.logger.info(f"Marked queued task {run_specific_id} for stopping. Stop flag set. DB update will be queued.")
        
        if tasks_processed_from_queue_count > 0:
             app.logger.info(f"Processed {tasks_processed_from_queue_count} tasks from SIMULATION_TASK_QUEUE for stopping.")

        # 2. Signal simulations that might be running or pending in DB
        # (already picked up by a worker or about to be)
        # Fetch IDs of simulations that are 'pending' or 'running' in the DB.
        # These might include tasks that were just dequeued by a worker but not yet updated to 'running',
        # or tasks that are actively running.
        temp_conn_for_read = get_db_connection()
        try:
            temp_cursor_for_read = temp_conn_for_read.cursor()
            # We are interested in any simulation that isn't already 'completed', 'error', or 'stopped'.
            # 'pending' means it was added to DB but not yet picked by worker (or worker hasn't updated status yet)
            # 'running' means worker picked it up and updated status.
            temp_cursor_for_read.execute("SELECT id FROM simulations WHERE status = 'pending' OR status = 'running'")
            simulations_to_stop_in_db_rows = temp_cursor_for_read.fetchall()
            for row in simulations_to_stop_in_db_rows:
                sim_id_db = row['id']
                SIMULATION_STOP_FLAGS[sim_id_db] = True # Ensure flag is set for worker to see
                sim_ids_to_mark_stopped_in_db.add(sim_id_db) # Add to set for batch DB update
                db_sims_found_count +=1
                app.logger.info(f"Marked DB simulation {sim_id_db} (status pending/running) for stopping. Stop flag set.")
        finally:
            if temp_conn_for_read:
                temp_conn_for_read.close()

        if db_sims_found_count > 0:
            app.logger.info(f"Found {db_sims_found_count} simulations in DB (pending/running) to mark for stopping.")

        # 3. Queue a batch update for all collected simulation IDs
        if sim_ids_to_mark_stopped_in_db:
            ids_list_for_db_update = list(sim_ids_to_mark_stopped_in_db)
            DB_WRITE_QUEUE.put({
                'type': 'BATCH_UPDATE_STATUS_TO_STOPPED',
                'data': {
                    'sim_ids': ids_list_for_db_update,
                    'error_message': "Stopped by 'Stop All' request.",
                    'end_time': datetime.now().isoformat()
                }
            })
            app.logger.info(f"Queued BATCH_UPDATE_STATUS_TO_STOPPED for {len(ids_list_for_db_update)} unique simulation IDs.")
        else:
            app.logger.info("No simulations found in queue or DB (pending/running) to stop.")

        total_stopped_or_marked = len(sim_ids_to_mark_stopped_in_db)
        return jsonify({
            'message': f"'Stop All' processed. {tasks_processed_from_queue_count} tasks from queue marked. {db_sims_found_count} DB entries (pending/running) marked. Total unique simulations for DB update: {total_stopped_or_marked}."
        }), 200

    except Exception as e:
        app.logger.error(f"Error in /api/simulations/stop_all: {str(e)}", exc_info=True)
        return jsonify({'status': 'error', 'message': f'Error stopping all simulations: {str(e)}'}), 500
    finally:
        pass # No direct connection to close here

# Removed HTML template creation function as it is unnecessary

# Main function
def run_optimizer_dashboard():
    """Run the dashboard application"""
    print("Starting dashboard application")
    
    # Initialize with default configuration if needed
    if schedule_data['config'] is None:
        print("Initializing with default configuration")
        schedule_data['config'] = load_scheduler_config()
        # Save it to disk to ensure it exists
        try:
            with open('scheduling_config.json', 'w') as f:
                json.dump(schedule_data['config'], f, indent=2)
            print("Created default scheduling_config.json")
        except Exception as e:
            print(f"Warning: Could not save default config: {str(e)}")
    
    # HTML template creation is no longer needed - assuming template already exists

    # Start simulation worker threads
    app.logger.info(f"Starting {NUM_WORKERS} simulation worker threads...")
    for i in range(NUM_WORKERS):
        worker_thread = threading.Thread(target=simulation_worker_thread_func, daemon=True)
        worker_thread.name = f"SimulationWorker-{i+1}"
        worker_thread.start()
        app.logger.info(f"Started worker thread: {worker_thread.name}")
    
    # Open browser in a separate thread
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Run the Flask app with specific host and port settings
    print("Starting Flask server on http://127.0.0.1:5000")
    app.logger.info("Listing all registered URL rules:")
    for rule in app.url_map.iter_rules():
        app.logger.info(f"Endpoint: {rule.endpoint}, Path: {str(rule)}, Methods: {','.join(rule.methods)}")
    app.logger.info("--- End of URL rule listing ---")
    app.run(debug=False, host='127.0.0.1', port=5000, threaded=True)

# Additional functions for working with IDP forecasts
def load_scheduling_data(idp_file):
    """
    Load all necessary data for scheduling:
    1. Forecast from IDP file
    2. Account FTE from account_fte.csv
    3. Team restrictions from team_restrictions.csv
    4. Allowed start times from start_times.csv
    
    Returns tuple: (forecast_df, account_fte_df, team_restrictions_df, allowed_start_times)
    """
    logging.info(f"Loading scheduling data from {idp_file}")
    
    try:
        # Load forecast data
        forecast_df = pd.read_csv(idp_file)
        logging.info(f"Loaded forecast data with {len(forecast_df)} rows")
        
        # Check if Day column exists, if not, try to run the fix_day_column script
        if 'Day' not in forecast_df.columns:
            logging.info(f"Day column not found in forecast, attempting to run fix_day_column.py")
            try:
                # Import fix_day_column function directly if possible
                from add_day_column import add_day_column
                forecast_df = add_day_column(forecast_df)
                logging.info(f"Successfully added Day column to forecast")
            except ImportError:
                # Fall back to running the script as a subprocess
                logging.info(f"Running add_day_column.py as a subprocess")
                result = subprocess.run(['python', 'add_day_column.py', '--input', idp_file, '--output', 'idp_forecast_with_day.csv'],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                if result.returncode == 0:
                    logging.info(f"add_day_column.py succeeded, loading idp_forecast_with_day.csv")
                    forecast_df = pd.read_csv('idp_forecast_with_day.csv')
                else:
                    logging.error(f"Failed to run add_day_column.py: {result.stderr}")
                    return None, None, None, None
        
        # Load account FTE data
        try:
            account_fte_df = pd.read_csv('account_fte.csv')
            logging.info(f"Loaded account FTE data")
        except Exception as e:
            logging.error(f"Error loading account_fte.csv: {str(e)}")
            # Create a default account_fte_df with a reasonable value
            logging.info(f"Creating default account FTE data with 30 agents")
            account_fte_df = pd.DataFrame({'Current_FTE': [30]})
        
        # Load team restrictions data
        try:
            team_restrictions_df = pd.read_csv('team_restrictions.csv')
            logging.info(f"Loaded team restrictions data")
        except Exception as e:
            logging.info(f"Team restrictions file not found, using empty restrictions")
            team_restrictions_df = pd.DataFrame(columns=['Agent', 'Restriction_Type', 'Value'])
        
        # Load allowed start times
        try:
            start_times_df = pd.read_csv('start_times.csv')
            logging.info(f"Loaded start times data with {len(start_times_df)} options")
            allowed_start_times = []
            
            # Check which column name is available for the start time
            time_column = 'start_time' if 'start_time' in start_times_df.columns else ('Start Time' if 'Start Time' in start_times_df.columns else 'Time')
            
            for _, row in start_times_df.iterrows():
                # Only include rows where 'Allowed' is 'Yes' if that column exists
                if 'Allowed' in start_times_df.columns and row['Allowed'] != 'Yes':
                    continue
                    
                time_str = row[time_column]
                allowed_start_times.append({
                    'time_str': time_str,
                    'hour': int(time_str.split(':')[0]),
                    'minute': int(time_str.split(':')[1])
                })
                
            logging.info(f"Using {len(allowed_start_times)} allowed start times from {time_column} column")
        except Exception as e:
            logging.warning(f"Start times file not found: {str(e)}")
            # Create default start times every hour from 8:00 to 14:00
            logging.info(f"Creating default start times from 08:00 to 14:00")
            allowed_start_times = []
            for hour in range(8, 15):
                time_str = f"{hour:02d}:00"
                allowed_start_times.append({
                    'time_str': time_str,
                    'hour': hour,
                    'minute': 0
                })
        
        return forecast_df, account_fte_df, team_restrictions_df, allowed_start_times
    
    except Exception as e:
        logging.error(f"Error loading scheduling data: {str(e)}")
        traceback.print_exc()
        return None, None, None, None

def process_required_staff(forecast_df):
    """
    Process forecast data into a required staff dictionary
    Returns a nested dictionary: {day: {time: required_staff}}
    """
    logging.info(f"Processing required staff from forecast")
    
    required_staff = {}
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    
    # Initialize required_staff with zeros
    for day in days:
        required_staff[day] = {}
        for hour in range(24):
            for minute in [0, 30]:
                time_str = f"{hour:02d}:{minute:02d}"
                required_staff[day][time_str] = 0
    
    # Fill in required staff from forecast
    for _, row in forecast_df.iterrows():
        day = row['Day']
        time = row['Time']
        fte = row['FTE']
        
        if day in required_staff and time in required_staff[day]:
            required_staff[day][time] = fte
    
    return required_staff

def create_agent_schedules(allowed_start_times, required_staff, total_agents, config):
    """
    Create initial agent schedules based on weighted demand distribution with team restrictions
    """
    logging.info(f"Creating initial agent schedules with team restrictions...")
    
    # Convert to int if it's not already
    total_agents = int(total_agents)
    
    # Get team constraints parameters
    team_size = config.get("team_constraints", {}).get("default_team_size", 12)
    enforce_team_start_times = config.get("team_constraints", {}).get("enforce_team_start_times", True)
    
    # Get day-off pattern settings
    allow_split_day_offs = config.get("day_off_patterns", {}).get("allow_split_day_offs", False)
    split_percentage = config.get("day_off_patterns", {}).get("split_day_offs_percentage", 30)
    allow_one_weekend_day = config.get("day_off_patterns", {}).get("allow_one_weekend_day", False)
    one_weekend_day_percentage = config.get("day_off_patterns", {}).get("one_weekend_day_percentage", 40)
    
    # Determine which patterns to use
    global DAY_OFF_PATTERNS
    
    # Start with consecutive patterns
    patterns = CONSECUTIVE_DAY_OFF_PATTERNS.copy()
    
    # Add split patterns if enabled
    if allow_split_day_offs:
        consecutive_count = len(CONSECUTIVE_DAY_OFF_PATTERNS)
        split_count = len(SPLIT_DAY_OFF_PATTERNS)
        
        # Calculate how many split patterns to include
        split_percentage_int = int(split_percentage)
        split_patterns_to_use = min(split_count, int((split_count * split_percentage_int) / 100))
        
        # Add split patterns to our patterns list
        patterns.extend(SPLIT_DAY_OFF_PATTERNS[:split_patterns_to_use])
        logging.info(f"Using split day-offs: {consecutive_count} consecutive + {split_patterns_to_use} split patterns")
    
    # Add one weekend day patterns if enabled
    if allow_one_weekend_day:
        one_weekend_count = len(ONE_WEEKEND_DAY_OFF_PATTERNS)
        one_weekend_day_percentage_int = int(one_weekend_day_percentage)
        
        # Calculate how many patterns to use based on percentage
        if one_weekend_day_percentage_int == 100:
            # If 100%, use only one weekend day patterns, remove consecutive patterns with both weekend days off
            patterns = [p for p in patterns if not ('Saturday' in p['off_days'] and 'Sunday' in p['off_days'])]
            patterns = [p for p in patterns if not ('Saturday' in p['work_days'] and 'Sunday' in p['work_days'])]
            patterns.extend(ONE_WEEKEND_DAY_OFF_PATTERNS)
            logging.info("Using only one weekend day patterns (100%)")
        else:
            # Add one weekend day patterns normally
            patterns.extend(ONE_WEEKEND_DAY_OFF_PATTERNS)
            logging.info(f"Using one weekend day patterns: Added {one_weekend_count} one-weekend-day patterns")
    
    # Set the final pattern list
    DAY_OFF_PATTERNS = patterns
    logging.info(f"Total patterns in use: {len(DAY_OFF_PATTERNS)}")
    
    # Get days
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    
    # Calculate total demand by day
    day_demands = {}
    for day in days:
        day_demands[day] = sum(required_staff[day].values()) if day in required_staff else 0
    
    # Calculate total demand
    total_demand = sum(day_demands.values())
    
    # Calculate day weights (higher demand = higher weight)
    day_weights = {day: (day_demands[day] / total_demand if total_demand > 0 else 1/len(days)) for day in days}
    
    # Log the day demand distribution
    sorted_days = sorted(day_weights.items(), key=lambda x: x[1], reverse=True)
    logging.info(f"Day demand distribution: {sorted_days}")
    
    # Calculate pattern weights based on demand
    if config["pattern_distribution"].get("use_dynamic_weights", True):
        pattern_weights = []
        
        for pattern in DAY_OFF_PATTERNS:
            # Calculate weight based on the sum of demand for days worked
            work_days_weight = sum(day_weights[day] for day in pattern['work_days'])
            # Normalize to ensure appropriate scaling
            normalized_weight = work_days_weight / 5  # 5 working days per pattern
            pattern_weights.append(normalized_weight)
        
        # Normalize the pattern weights to sum to 1
        weight_sum = sum(pattern_weights)
        if weight_sum > 0:
            pattern_weights = [w / weight_sum for w in pattern_weights]
        else: # Avoid division by zero if all weights are zero
            pattern_weights = [1/len(DAY_OFF_PATTERNS)] * len(DAY_OFF_PATTERNS)

    else:
        # Use equal weights for all patterns
        pattern_count = len(DAY_OFF_PATTERNS)
        pattern_weights = [1/pattern_count] * pattern_count
    
    # Log the calculated pattern weights
    for i, weight in enumerate(pattern_weights):
        logging.info(f"Pattern {i} ({DAY_OFF_PATTERNS[i]['name']}): {weight:.4f}")
    
    # Create a time-based demand profile
    time_demand = defaultdict(float)
    for time_str_key in [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]:
        time_demand[time_str_key] = sum(required_staff[day].get(time_str_key, 0) for day in days) / len(days)
    
    # Calculate weights for each start time
    start_time_weights = {}
    valid_start_times = [st["time_str"] for st in allowed_start_times]
    
    for start_time in valid_start_times:
        hour = int(start_time.split(":")[0])
        # Weight is based on demand in the next 8 hours (typical shift)
        weight = 0
        for h_offset in range(8): # 8 hours
            for m_offset in [0, 30]: # two 30-min intervals per hour
                current_hour_in_shift = (hour + h_offset) % 24
                time_key = f"{current_hour_in_shift:02d}:{m_offset:02d}"
                weight += time_demand.get(time_key, 0)
        start_time_weights[start_time] = weight
    
    # Normalize start time weights
    total_weight = sum(start_time_weights.values())
    if total_weight > 0:
        for st in start_time_weights:
            start_time_weights[st] /= total_weight
    else:
        # If total_weight is 0, use equal weights
        if start_time_weights: # Check if dict is not empty
             for st in start_time_weights:
                start_time_weights[st] = 1 / len(start_time_weights)
    
    # Sort start times by weight (highest first)
    sorted_times = sorted(start_time_weights.keys(), key=lambda x: start_time_weights.get(x, 0), reverse=True)
    
    # Calculate number of teams
    num_teams = math.ceil(total_agents / team_size) if team_size > 0 else 0
    logging.info(f"Creating {num_teams} teams with {team_size} agents each")
    
    # Distribute start times to teams (one start time per team)
    team_start_times = {}
    for i in range(num_teams):
        # Choose start time for team based on weights, cycling through the sorted times
        # but use the 5 highest weighted times more frequently to ensure better coverage
        if sorted_times: # Ensure sorted_times is not empty
            if i < 5:
                team_start_time = sorted_times[i % min(5, len(sorted_times))]
            else:
                team_start_time = sorted_times[i % len(sorted_times)]
            team_name = f"Team_{i+1:02d}"
            team_start_times[team_name] = team_start_time
        else: # Fallback if no valid start times
            team_name = f"Team_{i+1:02d}"
            team_start_times[team_name] = "09:00" # Default start time
            logging.warning(f"No valid start times found, defaulting team {team_name} to 09:00")


    # Create day-off pattern distribution based on demand
    agent_patterns = []
    
    # Calculate target counts based on pattern weights
    target_counts = [round(total_agents * weight) for weight in pattern_weights]
    
    # Adjust to ensure we have exactly total_agents
    current_sum = sum(target_counts)
    diff = total_agents - current_sum
    
    # Distribute or remove difference based on weights (preferentially adjust higher weighted patterns)
    if diff != 0:
        weighted_indices = sorted(range(len(target_counts)), key=lambda k: pattern_weights[k], reverse=(diff > 0))
        for i in range(abs(diff)):
            idx_to_adjust = weighted_indices[i % len(weighted_indices)]
            target_counts[idx_to_adjust] += 1 if diff > 0 else -1
            # Ensure counts don't go negative
            if target_counts[idx_to_adjust] < 0: target_counts[idx_to_adjust] = 0


    # Create the agent patterns list
    for pattern_idx, count in enumerate(target_counts):
        agent_patterns.extend([pattern_idx] * count)
    
    # Shuffle the patterns for fairness
    random.shuffle(agent_patterns)
    
    # Create agent schedules with team assignments
    agent_schedules = {}
    
    # Calculate how many agents to assign to each team
    agents_per_team = []
    if num_teams > 0:
        base_team_size = total_agents // num_teams
        remainder_agents = total_agents % num_teams
        agents_per_team = [base_team_size + 1] * remainder_agents + [base_team_size] * (num_teams - remainder_agents)

    
    # If one weekend day percentage is 100%, prioritize those patterns
    if allow_one_weekend_day and int(one_weekend_day_percentage) == 100:
        # Group patterns by type (weekend, non-weekend)
        one_weekend_patterns = []
        other_patterns = []
        
        for idx, pattern in enumerate(DAY_OFF_PATTERNS):
            # Check if it's a one weekend day pattern (contains either Saturday or Sunday, but not both)
            if ('Saturday' in pattern['off_days'] and 'Sunday' not in pattern['off_days']) or \
               ('Sunday' in pattern['off_days'] and 'Saturday' not in pattern['off_days']):
                one_weekend_patterns.append(idx)
            else:
                other_patterns.append(idx)
        
        logging.info(f"One weekend day patterns: {one_weekend_patterns}")
        logging.info(f"Other patterns: {other_patterns}")
    
    agent_id = 1
    for team_idx in range(num_teams):
        team_name = f"Team_{team_idx+1:02d}"
        team_start_time = team_start_times.get(team_name, "09:00") # Default if not found
        team_size_actual = agents_per_team[team_idx] if team_idx < len(agents_per_team) else 0

        
        for _ in range(team_size_actual):
            if agent_id > total_agents:
                break
                
            # Create agent with team assigned
            agent_name = f"Agent_{agent_id:03d}"
            
            # Special handling for one weekend day with 100% setting
            current_agent_pattern_idx_from_distribution = -1
            if allow_one_weekend_day and int(one_weekend_day_percentage) == 100 and one_weekend_patterns:
                # Alternate between one weekend day patterns for even distribution
                # Ensure agent_id is used safely with modulo, assuming one_weekend_patterns is not empty if this branch is taken
                current_agent_pattern_idx_from_distribution = one_weekend_patterns[(agent_id -1) % len(one_weekend_patterns)]
            else:
                # Use the pre-computed pattern distribution, ensuring agent_id is within bounds
                if agent_patterns: # Check if agent_patterns is not empty
                    current_agent_pattern_idx_from_distribution = agent_patterns[min(agent_id - 1, len(agent_patterns) - 1)]
                else: # Fallback if agent_patterns is empty
                    current_agent_pattern_idx_from_distribution = 0 # Default to first pattern
                    logging.warning("Agent patterns list is empty, defaulting to first pattern.")


            assigned_pattern_idx = -1
            assigned_pattern = None

            if 0 <= current_agent_pattern_idx_from_distribution < len(DAY_OFF_PATTERNS):
                 initial_pattern_candidate = DAY_OFF_PATTERNS[current_agent_pattern_idx_from_distribution]
            else: # Fallback if index is out of bounds
                initial_pattern_candidate = DAY_OFF_PATTERNS[0]
                current_agent_pattern_idx_from_distribution = 0
                logging.warning(f"Pattern index out of bounds, defaulting to first pattern for agent {agent_name}")


            # Check if the initial pattern candidate is HOOP compliant
            if is_agent_shift_strictly_within_hoop(team_start_time, initial_pattern_candidate['work_days'], required_staff, config):
                assigned_pattern_idx = current_agent_pattern_idx_from_distribution
                assigned_pattern = initial_pattern_candidate
            else:
                logging.warning(f"Agent {agent_name} (Team {team_name}, Start {team_start_time}): Initial pattern {initial_pattern_candidate['name']} violates HOOP. Searching for alternatives.")
                found_alternative = False
                # Iterate through all available patterns to find a HOOP-compliant one
                for p_idx, p_alternative in enumerate(DAY_OFF_PATTERNS):
                    if p_idx == current_agent_pattern_idx_from_distribution: # Already checked this one
                        continue
                    if is_agent_shift_strictly_within_hoop(team_start_time, p_alternative['work_days'], required_staff, config):
                        assigned_pattern_idx = p_idx
                        assigned_pattern = p_alternative
                        found_alternative = True
                        logging.info(f"Agent {agent_name}: Reassigned to pattern {assigned_pattern['name']} (Index {p_idx}) for start {team_start_time} due to HOOP.")
                        break # Found a compliant alternative
                    else: # This specific alternative (pattern) was rejected due to HOOP
                        logging.warning(f"Rejected shift for Agent {agent_name} with pattern '{p_alternative['name']}' starting at {team_start_time} due to HOOP violation.")
                
                if not found_alternative:
                    logging.error(f"CRITICAL HOOP VIOLATION (Initial Assignment): Agent {agent_name} (Team {team_name}) could NOT be assigned a HOOP-compliant pattern for start time {team_start_time}. This agent will NOT be scheduled with this start time.")
            
            if assigned_pattern:
                agent_schedules[agent_name] = {
                    'team': team_name,
                    'start_time': team_start_time,
                    'pattern_idx': assigned_pattern_idx,
                    'off_days': assigned_pattern['off_days'],
                    'work_days': assigned_pattern['work_days']
                }
            # If assigned_pattern is None, this agent is not added to agent_schedules, effectively skipping them.
            
            agent_id += 1
    
    logging.info(f"Created initial schedules for {len(agent_schedules)} agents in {num_teams} teams")
    return agent_schedules

if __name__ == '__main__':
    try:
        print("Starting main function")
        # Start the database writer thread
        writer_thread = threading.Thread(target=database_writer_thread_func, daemon=True)
        writer_thread.start()
        print("Database writer thread started.")

        run_optimizer_dashboard()
    except Exception as e:
        print(f"Error in main: {str(e)}")
        traceback.print_exc()
