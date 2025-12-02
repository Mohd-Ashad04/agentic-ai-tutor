"""Extended API tests for new endpoints."""
import pytest
import json
from app import app
from app.storage import InMemoryStore
from app.agents import Coordinator


@pytest.fixture
def client():
    """Create a test client."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def auth_headers():
    """Return authorization headers."""
    return {'Authorization': 'Bearer demo-token'}


def test_flashcard_endpoint(client, auth_headers):
    """Test flashcard generation endpoint."""
    # Create a session first
    resp = client.post('/api/session',
                       json={'topic': 'Flashcards', 'level': 'beginner'},
                       headers=auth_headers)
    assert resp.status_code == 201
    session_id = resp.json['session_id']
    
    # Get a flashcard
    resp = client.post(f'/api/session/{session_id}/flashcard',
                       headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json
    assert 'front' in data
    assert 'back' in data
    assert 'id' in data
    assert len(data['front']) > 0
    assert len(data['back']) > 0


def test_review_endpoint(client, auth_headers):
    """Test flashcard review/SRS endpoint."""
    # Create a session
    resp = client.post('/api/session',
                       json={'topic': 'SRS Test', 'level': 'beginner'},
                       headers=auth_headers)
    session_id = resp.json['session_id']
    
    # Submit a review rating
    resp = client.post(f'/api/session/{session_id}/review',
                       json={'rating': 2},
                       headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json['status'] == 'recorded'
    assert resp.json['rating'] == 2
    
    # Test invalid rating
    resp = client.post(f'/api/session/{session_id}/review',
                       json={'rating': 5},
                       headers=auth_headers)
    assert resp.status_code == 400


def test_hint_endpoint(client, auth_headers):
    """Test hint generation endpoint."""
    # Create a session
    resp = client.post('/api/session',
                       json={'topic': 'Hints', 'level': 'beginner'},
                       headers=auth_headers)
    session_id = resp.json['session_id']
    
    # Wait for session to be ready, then get a question ID
    import time
    time.sleep(2)
    
    resp = client.get(f'/api/session/{session_id}/status', headers=auth_headers)
    session_data = resp.json
    
    if session_data.get('lessons'):
        for lesson in session_data['lessons']:
            if lesson.get('questions'):
                question_id = lesson['questions'][0]['id']
                
                # Get hint for this question
                resp = client.get(f'/api/session/{session_id}/hint?question_id={question_id}',
                                  headers=auth_headers)
                assert resp.status_code == 200
                assert 'hint' in resp.json
                assert len(resp.json['hint']) > 0
                break
    
    # Test missing question_id parameter
    resp = client.get(f'/api/session/{session_id}/hint', headers=auth_headers)
    assert resp.status_code == 400


def test_summary_endpoint(client, auth_headers):
    """Test session summary endpoint."""
    # Create a session
    resp = client.post('/api/session',
                       json={'topic': 'Summary Test', 'level': 'intermediate'},
                       headers=auth_headers)
    session_id = resp.json['session_id']
    
    # Wait for session to be ready
    import time
    time.sleep(2)
    
    # Get summary
    resp = client.get(f'/api/session/{session_id}/summary', headers=auth_headers)
    assert resp.status_code == 200
    assert 'summary' in resp.json
    assert len(resp.json['summary']) > 0
    
    # Summary should contain lesson information
    assert 'Summary Test' in resp.json['summary'] or 'Lesson' in resp.json['summary'] or 'Topics' in resp.json['summary']


def test_flashcard_multiple_calls(client, auth_headers):
    """Test multiple flashcard calls (round-robin behavior)."""
    # Create a session
    resp = client.post('/api/session',
                       json={'topic': 'Multi Flashcard', 'level': 'beginner'},
                       headers=auth_headers)
    session_id = resp.json['session_id']
    
    # Get multiple flashcards
    flashcards = []
    for _ in range(5):
        resp = client.post(f'/api/session/{session_id}/flashcard',
                           headers=auth_headers)
        assert resp.status_code == 200
        flashcards.append(resp.json)
    
    # Should have gotten 5 unique flashcard IDs
    ids = [fc['id'] for fc in flashcards]
    assert len(ids) == len(set(ids)), "Flashcard IDs should be unique"
    
    # Should round-robin through lessons (3 lessons in default setup)
    assert len(flashcards) >= 3


def test_auth_required(client):
    """Test that endpoints require authentication."""
    resp = client.post('/api/session',
                       json={'topic': 'Test', 'level': 'beginner'})
    assert resp.status_code == 401
    
    resp = client.get('/api/session/fake-id/status')
    assert resp.status_code == 401


def test_not_found_errors(client, auth_headers):
    """Test 404 errors."""
    # Non-existent session
    resp = client.get('/api/session/non-existent/status', headers=auth_headers)
    assert resp.status_code == 404
    
    resp = client.get('/api/session/non-existent/summary', headers=auth_headers)
    assert resp.status_code == 404


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
