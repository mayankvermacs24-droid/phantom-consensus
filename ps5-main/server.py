"""
server.py — Lightweight HTTP server for Phantom Consensus Engine.
Uses only Python standard library.

Usage:
    python server.py [port]
    Default port: 8080
"""

import http.server
import json
import os
import sys
import io
import tempfile
import shutil
import urllib.parse
import webbrowser
import time
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DASHBOARD_DIR = os.path.join(BASE_DIR, 'dashboard')
DEFAULT_DATA = os.path.join(BASE_DIR, 'data', 'raw')
SRC_DIR = os.path.join(BASE_DIR, 'src')

sys.path.insert(0, SRC_DIR)

from data_loader import load_all
from data_cleaner import clean_all
from feature_engine import engineer_features
from strategic_logic import apply_strategic_filters
from consensus_builder import build_consensus
from output_formatter import format_output


def run_engine_with_logs(data_dir):
    """Run the engine pipeline and capture logs. Returns (result, logs, ui_data)."""
    logs = []
    start_time = time.time()

    def log(msg):
        logs.append(msg)

    log("[STAGE 1] Loading raw data...")
    raw_data = load_all(data_dir)
    raw_counts = {k: len(v) for k, v in raw_data.items()}
    log(f"  Loaded: {raw_counts['representatives']} reps, {raw_counts['proposals']} proposals, "
        f"{raw_counts['objections']} objections, {raw_counts['relations']} relations")

    if not raw_data['representatives']:
        log("[WARNING] No representatives found.")
        empty = {'final_agreement': {'proposals': [], 'supporting_reps': []}, 'alliances': []}
        return empty, logs, {}

    log("[STAGE 2] Cleaning and sanitizing data...")
    old_stdout = sys.stdout
    sys.stdout = cap = io.StringIO()
    cleaned_data = clean_all(raw_data)
    sys.stdout = old_stdout
    for ln in cap.getvalue().strip().split('\n'):
        if ln.strip():
            logs.append(ln)
    clean_counts = {k: len(v) for k, v in cleaned_data.items()}
    log(f"  After cleaning: {clean_counts['representatives']} reps, {clean_counts['proposals']} proposals, "
        f"{clean_counts['objections']} objections, {clean_counts['relations']} relations")

    if not cleaned_data['representatives'] or not cleaned_data['proposals']:
        log("[WARNING] No valid data after cleaning.")
        empty = {'final_agreement': {'proposals': [], 'supporting_reps': []}, 'alliances': []}
        return empty, logs, {}

    log("[STAGE 3] Engineering features...")
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()
    engineered_data = engineer_features(cleaned_data)
    sys.stdout = old_stdout
    log("  Computed: relationship scores, objection weights, viability scores")
    for p in engineered_data['proposals']:
        log(f"    {p['id']}: priority={p['priority']}, controversy={p['controversy']:.3f}, "
            f"viability={p['viability']:.3f}, objectors={p['num_objectors']}")

    log("[STAGE 4] Applying strategic filters...")
    old_stdout = sys.stdout
    sys.stdout = cap = io.StringIO()
    strategic_data = apply_strategic_filters(engineered_data)
    sys.stdout = old_stdout
    for ln in cap.getvalue().strip().split('\n'):
        if ln.strip():
            logs.append(ln)

    log("[STAGE 5] Building consensus...")
    old_stdout = sys.stdout
    sys.stdout = cap = io.StringIO()
    consensus_result = build_consensus(strategic_data)
    sys.stdout = old_stdout
    for ln in cap.getvalue().strip().split('\n'):
        if ln.strip():
            logs.append(ln)

    log("[STAGE 6] Formatting output...")
    formatted = format_output(consensus_result)
    elapsed = time.time() - start_time
    log(f"  Engine complete — {elapsed:.3f} seconds")

    ui_data = {
        'raw_counts': raw_counts,
        'clean_counts': clean_counts,
        'representatives': cleaned_data['representatives'],
        'proposals': engineered_data['proposals'],
        'relations': [
            {'from': r['from'], 'to': r['to'], 'trust': r['trust'],
             'rivalry': r['rivalry'], 'betrayal_prob': r['betrayal_prob'],
             'relationship_score': r.get('relationship_score', 0)}
            for r in engineered_data['relations']
        ],
        'trojans': list(strategic_data.get('trojan_ids', set())),
        'infiltrators': list(strategic_data.get('infiltrator_ids', set())),
        'poisons': list(strategic_data.get('poison_ids', set())),
        'alliances': strategic_data.get('alliances', []),
        'supporters': formatted['final_agreement']['supporting_reps'],
        'selected_proposals': formatted['final_agreement']['proposals'],
        'elapsed': round(elapsed, 3),
    }
    return formatted, logs, ui_data


def parse_multipart(rfile, content_type, content_length):
    """Parse multipart/form-data without the deprecated cgi module."""
    boundary = None
    for part in content_type.split(';'):
        part = part.strip()
        if part.startswith('boundary='):
            boundary = part.split('=', 1)[1].strip('"')
            break
    if not boundary:
        return {}
    raw_body = rfile.read(content_length)
    parts = raw_body.split(b'--' + boundary.encode())
    files = {}
    for part in parts:
        if b'\r\n\r\n' not in part:
            continue
        header_block, body = part.split(b'\r\n\r\n', 1)
        body = body.rstrip(b'\r\n')
        headers_text = header_block.decode('utf-8', errors='replace')
        name_match = re.search(r'name="([^"]+)"', headers_text)
        if name_match:
            files[name_match.group(1)] = body
    return files


MIME_TYPES = {
    '.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript',
    '.json': 'application/json', '.png': 'image/png', '.ico': 'image/x-icon',
}


class PhantomHandler(http.server.BaseHTTPRequestHandler):

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == '/':
            path = '/index.html'
        filepath = os.path.normpath(os.path.join(DASHBOARD_DIR, path.lstrip('/')))
        if not filepath.startswith(os.path.normpath(DASHBOARD_DIR)):
            self.send_error(403)
            return
        if os.path.isfile(filepath):
            ext = os.path.splitext(filepath)[1]
            with open(filepath, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', MIME_TYPES.get(ext, 'application/octet-stream'))
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_error(404)

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path == '/api/run':
            return self.handle_run()
        self.send_error(404)

    def handle_run(self):
        content_type = self.headers.get('Content-Type', '')
        content_length = int(self.headers.get('Content-Length', 0))
        data_dir = DEFAULT_DATA
        tmp_dir = None
        logs = []
        try:
            if 'multipart/form-data' in content_type and content_length > 0:
                tmp_dir = tempfile.mkdtemp(prefix='phantom_upload_')
                files = parse_multipart(self.rfile, content_type, content_length)
                exts = {'representatives': '.json', 'proposals': '.json',
                        'objections': '.json', 'relations': '.csv'}
                for field, body in files.items():
                    if field in exts:
                        with open(os.path.join(tmp_dir, field + exts[field]), 'wb') as f:
                            f.write(body)
                if os.path.exists(os.path.join(tmp_dir, 'representatives.json')):
                    data_dir = tmp_dir
            elif content_length > 0:
                self.rfile.read(content_length)

            result, logs, ui_data = run_engine_with_logs(data_dir)
            response = {'success': True, 'result': result, 'logs': logs, 'ui': ui_data}
            body = json.dumps(response, indent=2, default=str).encode('utf-8')
            self.send_response(200)
        except Exception as e:
            response = {'success': False, 'error': str(e), 'logs': logs}
            body = json.dumps(response).encode('utf-8')
            self.send_response(500)
        finally:
            if tmp_dir and os.path.exists(tmp_dir):
                shutil.rmtree(tmp_dir, ignore_errors=True)

        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        sys.stderr.write(f"[SERVER] {args[0]}\n")


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    server = http.server.HTTPServer(('localhost', port), PhantomHandler)
    print(f"\n  Phantom Consensus Server -> http://localhost:{port}\n")
    webbrowser.open(f'http://localhost:{port}')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Shutting down.")
        server.shutdown()


if __name__ == '__main__':
    main()
