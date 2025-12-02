
import os
import json
from app import app as flask_app
os.environ['TUTOR_TOKEN'] = 'demo-token'

def test_create_and_get_session(monkeypatch):
    client = flask_app.test_client()
    res = client.post('/api/session', json={'topic':'testing','level':'beginner'}, headers={'Authorization':'Bearer demo-token'})
    assert res.status_code == 201
    data = res.get_json()
    sid = data['session_id']

    res2 = client.get(f'/api/session/{sid}/status', headers={'Authorization':'Bearer demo-token'})
    assert res2.status_code == 200
    sess = res2.get_json()
    assert sess['topic'] == 'testing'
