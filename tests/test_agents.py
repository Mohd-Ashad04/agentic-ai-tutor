
from app.agents import PlannerAgent, TutorAgent, QuizAgent, FeedbackAgent
def test_planner():
    p = PlannerAgent()
    lessons = p.plan('math')
    assert len(lessons) == 3

def test_tutor_and_quiz():
    t = TutorAgent()
    q = QuizAgent()
    ex = t.explain('Intro to math')
    assert 'Explanation' in ex
    qs = q.generate_questions('Intro to math')
    assert isinstance(qs, list)
    assert len(qs) >= 1

def test_feedback():
    f = FeedbackAgent()
    question = {'question': "What's the key idea?"}
    res = f.grade(question, 'This shows the key concept and example')
    assert 'score' in res and 'feedback' in res
