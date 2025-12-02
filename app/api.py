
from flask import Blueprint, request, jsonify, current_app
import uuid, time
from .storage import InMemoryStore
from .agents import Coordinator
from .auth import token_required

api_bp = Blueprint('api', __name__)
storage = InMemoryStore()
coord = Coordinator(storage)

@api_bp.route('/session', methods=['POST'])
@token_required
def create_session():
    payload = request.get_json() or {}
    topic = payload.get('topic','sample topic')
    level = payload.get('level','beginner')
    session_id = str(uuid.uuid4())
    # For demo, run orchestration synchronously
    coord.start_session(session_id, topic, level)
    return jsonify({'session_id':session_id, 'status':'started'}), 201

@api_bp.route('/session/<session_id>/status', methods=['GET'])
@token_required
def get_status(session_id):
    sess = storage.get_session(session_id)
    if not sess:
        return jsonify({'error':'not found'}), 404
    return jsonify(sess), 200

@api_bp.route('/session/<session_id>/answer', methods=['POST'])
@token_required
def submit_answer(session_id):
    data = request.get_json() or {}
    qid = data.get('question_id')
    answer = data.get('answer','')
    if not qid:
        return jsonify({'error':'question_id required'}),400
    res = coord.grade_answer(session_id, qid, answer)
    if res is None:
        return jsonify({'error':'question not found'}),404
    return jsonify(res),200

@api_bp.route('/session/<session_id>/flashcard', methods=['POST'])
@token_required
def get_flashcard(session_id):
    """Get the next flashcard for the session."""
    sess = storage.get_session(session_id)
    if not sess:
        return jsonify({'error':'session not found'}), 404
    
    flashcard = coord.get_next_flashcard(session_id)
    return jsonify(flashcard), 200

@api_bp.route('/session/<session_id>/review', methods=['POST'])
@token_required
def submit_review(session_id):
    """Record flashcard review rating (SRS)."""
    data = request.get_json() or {}
    rating = data.get('rating')
    
    if rating not in (0, 1, 2):
        return jsonify({'error':'rating must be 0 (Again), 1 (Hard), or 2 (Good)'}), 400
    
    sess = storage.get_session(session_id)
    if not sess:
        return jsonify({'error':'session not found'}), 404
    
    success = coord.record_flashcard_review(session_id, rating)
    if not success:
        return jsonify({'error':'failed to record review'}), 500
    
    return jsonify({'status':'recorded', 'rating': rating}), 200

@api_bp.route('/session/<session_id>/hint', methods=['GET'])
@token_required
def get_hint(session_id):
    """Get a hint for a specific question."""
    question_id = request.args.get('question_id')
    if not question_id:
        return jsonify({'error':'question_id parameter required'}), 400
    
    sess = storage.get_session(session_id)
    if not sess:
        return jsonify({'error':'session not found'}), 404
    
    hint = coord.get_hint(session_id, question_id)
    return jsonify({'hint': hint}), 200

@api_bp.route('/session/<session_id>/summary', methods=['GET'])
@token_required
def get_summary(session_id):
    """Get a summary of the session."""
    sess = storage.get_session(session_id)
    if not sess:
        return jsonify({'error':'session not found'}), 404
    
    summary = coord.get_summary(session_id)
    return jsonify({'summary': summary}), 200

@api_bp.route('/sessions', methods=['GET'])
@token_required
def list_sessions():
    return jsonify(storage.list_sessions()), 200
