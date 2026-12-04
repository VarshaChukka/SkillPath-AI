from uuid import uuid4
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.quiz_bank import BANK


def account(client):
    email = f'{uuid4().hex}@example.com'
    data = {'email': email, 'password': 'StrongPass123', 'full_name': 'Workflow Tester'}
    assert client.post('/api/auth/register', json=data).status_code == 201
    token = client.post('/api/auth/login', json=data).json()['access_token']
    return {'Authorization': f'Bearer {token}'}


def test_revision_workflow():
    c = TestClient(app)
    h = account(c)
    other = account(c)
    role = 'Machine Learning Engineer'
    assert c.patch('/api/learner/profile', headers=h, json={'target_role': role, 'time_budget': 24}).status_code == 200
    assert c.patch('/api/learner/profile', headers=h, json={'target_role': 'not a role'}).status_code == 422
    assert c.put('/api/learner/skills', headers=h, json={'skill_id':'python','proficiency':.4}).status_code == 200
    q = c.get('/api/quizzes/python', headers=h).json()
    assert len(q) == 5 and all('answer' not in x for x in q)
    assert c.post('/api/quizzes/python', headers=h, json={'answers':[0]}).status_code == 422
    score = c.post('/api/quizzes/python', headers=h, json={'answers':[x[2] for x in BANK['python']]})
    assert score.status_code == 200 and score.json()['score'] == 1
    payload = {'target_role':role,'proficiency':{}}
    r = c.post('/api/roadmaps', headers=h, json=payload)
    assert r.status_code == 200 and 0 < r.json()['total_duration_hours'] <= 24
    course = r.json()['roadmap'][0]['course_id']
    assert c.post('/api/courses/complete', headers=other, json={'course_id':course}).status_code == 403
    for _ in range(2):
        assert c.post('/api/courses/complete', headers=h, json={'course_id':course}).status_code == 200
    p = c.get('/api/progress', headers=h).json()
    assert p['completed'] == [course]
    assert p['skills'][0]['source'] == 'quiz' and p['skills'][0]['proficiency'] == 1
    assert c.get('/api/roadmaps', headers=other).json() == []
    assert c.delete('/api/learner/skills/python', headers=other).status_code == 404
    assert c.delete('/api/learner/skills/python', headers=h).status_code == 200
    assert c.get('/api/learner/skills', headers=h).json() == []
    assert c.post('/api/skill-gap', json={'target_role':role,'proficiency':{'python':2}}).status_code == 422
    assert c.get('/api/progress', headers={'Authorization':'Bearer invalid'}).status_code == 401
