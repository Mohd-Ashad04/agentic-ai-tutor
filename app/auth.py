
from functools import wraps
from flask import request, jsonify
import os

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization','')
        token = None
        if auth.startswith('Bearer '):
            token = auth.split(' ',1)[1].strip()
        expected = os.environ.get('TUTOR_TOKEN', 'demo-token')
        if not token or token != expected:
            return jsonify({'error':'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated
