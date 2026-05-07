"""
NUI (Natural User Interface) Enterprise Application
Hand Tracking & 3D Interaction System
"""

from flask import Flask, render_template, jsonify, request, session
from flask_cors import CORS
from datetime import datetime
import json
import os
import uuid
from db import (
    init_db, get_db_connection,
    log_session, update_session, get_sessions,
    log_gesture, get_gestures, get_gesture_stats,
    save_interaction, get_interactions,
    get_system_stats, log_error,
    get_recent_activity, get_analytics_data
)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'nui-enterprise-secret-2024-stark')
CORS(app, supports_credentials=True)

# ─── Initialize Database ──────────────────────────────────────────────────────
with app.app_context():
    init_db()

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Main NUI Application Interface"""
    session_id = str(uuid.uuid4())
    session['session_id'] = session_id
    session['start_time'] = datetime.now().isoformat()
    user_agent = request.headers.get('User-Agent', 'Unknown')
    log_session(session_id, user_agent)
    return render_template('index.html', session_id=session_id)

@app.route('/dashboard')
def dashboard():
    """Enterprise Analytics Dashboard"""
    stats = get_system_stats()
    return render_template('dashboard.html', stats=stats)

@app.route('/analytics')
def analytics():
    """Detailed Analytics View"""
    return render_template('analytics.html')

# ─── API Endpoints ────────────────────────────────────────────────────────────

@app.route('/api/session/start', methods=['POST'])
def api_session_start():
    data = request.get_json() or {}
    session_id = session.get('session_id', str(uuid.uuid4()))
    session['session_id'] = session_id
    return jsonify({
        'status': 'ok',
        'session_id': session_id,
        'timestamp': datetime.now().isoformat(),
        'message': 'NUI Session initialized'
    })

@app.route('/api/session/end', methods=['POST'])
def api_session_end():
    data = request.get_json() or {}
    session_id = session.get('session_id')
    if session_id:
        duration = data.get('duration', 0)
        gesture_count = data.get('gesture_count', 0)
        update_session(session_id, duration, gesture_count)
    return jsonify({'status': 'ok', 'message': 'Session ended'})

@app.route('/api/gesture/log', methods=['POST'])
def api_log_gesture():
    data = request.get_json() or {}
    session_id = session.get('session_id', 'anonymous')
    gesture_type = data.get('gesture_type', 'unknown')
    confidence = data.get('confidence', 0.0)
    hand_position = json.dumps(data.get('hand_position', {}))
    action_triggered = data.get('action_triggered', '')
    log_gesture(session_id, gesture_type, confidence, hand_position, action_triggered)
    return jsonify({'status': 'ok', 'logged': gesture_type})

@app.route('/api/interaction/save', methods=['POST'])
def api_save_interaction():
    data = request.get_json() or {}
    session_id = session.get('session_id', 'anonymous')
    interaction_type = data.get('type', 'unknown')
    object_id = data.get('object_id', '')
    parameters = json.dumps(data.get('parameters', {}))
    save_interaction(session_id, interaction_type, object_id, parameters)
    return jsonify({'status': 'ok'})

@app.route('/api/stats', methods=['GET'])
def api_stats():
    stats = get_system_stats()
    return jsonify(stats)

@app.route('/api/gesture/stats', methods=['GET'])
def api_gesture_stats():
    stats = get_gesture_stats()
    return jsonify(stats)

@app.route('/api/sessions', methods=['GET'])
def api_sessions():
    limit = request.args.get('limit', 20, type=int)
    sessions_data = get_sessions(limit)
    return jsonify(sessions_data)

@app.route('/api/gestures', methods=['GET'])
def api_gestures():
    limit = request.args.get('limit', 50, type=int)
    session_id = request.args.get('session_id', None)
    gestures = get_gestures(limit, session_id)
    return jsonify(gestures)

@app.route('/api/interactions', methods=['GET'])
def api_interactions():
    limit = request.args.get('limit', 30, type=int)
    interactions = get_interactions(limit)
    return jsonify(interactions)

@app.route('/api/activity/recent', methods=['GET'])
def api_recent_activity():
    activity = get_recent_activity()
    return jsonify(activity)

@app.route('/api/analytics', methods=['GET'])
def api_analytics():
    period = request.args.get('period', '7d')
    data = get_analytics_data(period)
    return jsonify(data)

@app.route('/api/error/log', methods=['POST'])
def api_log_error():
    data = request.get_json() or {}
    session_id = session.get('session_id', 'anonymous')
    error_type = data.get('type', 'unknown')
    message = data.get('message', '')
    log_error(session_id, error_type, message)
    return jsonify({'status': 'logged'})

@app.route('/api/health', methods=['GET'])
def api_health():
    try:
        conn = get_db_connection()
        conn.close()
        db_status = 'connected'
    except:
        db_status = 'error'
    return jsonify({
        'status': 'operational',
        'database': db_status,
        'timestamp': datetime.now().isoformat(),
        'version': '2.0.0-enterprise'
    })

# ─── Error Handlers ───────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not found', 'code': 404}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error', 'code': 500}), 500

# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════════════════╗
    ║     NUI ENTERPRISE — Hand Tracking Interface         ║
    ║     Version 2.0.0 | Stark Industries Protocol       ║
    ╚══════════════════════════════════════════════════════╝
    Server running at http://localhost:5000
    """)
    app.run(debug=True, host='0.0.0.0', port=5000)
