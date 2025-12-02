
"""Agents with optional LLM-backed Tutor and Quiz generation."""
import time, uuid, random, logging, os
from typing import List, Dict

logger = logging.getLogger(__name__)


def _generate_with_openai(prompt: str, max_tokens: int = 256) -> str:
    """Generate text using OpenAI API."""
    try:
        from openai import OpenAI
    except ImportError:
        raise RuntimeError('openai library not installed') from None
    
    api_key = os.environ.get('AI_API_KEY')
    if not api_key:
        raise RuntimeError('AI_API_KEY not set')
    
    client = OpenAI(api_key=api_key)
    messages = [
        {"role": "system", "content": "You are a helpful tutoring assistant."},
        {"role": "user", "content": prompt}
    ]
    
    try:
        resp = client.chat.completions.create(
            model='gpt-4o-mini',
            messages=messages,
            max_tokens=max_tokens,
            temperature=0.2
        )
        return resp.choices[0].message.content
    except Exception as e:
        logger.error('OpenAI API error: %s', e)
        raise RuntimeError(f'OpenAI generation failed: {e}') from e


def _generate_with_gemini(prompt: str, max_tokens: int = 256) -> str:
    """Generate text using Google Gemini API."""
    try:
        import google.generativeai as genai
    except ImportError:
        raise RuntimeError('google-generativeai library not installed') from None
    
    api_key = os.environ.get('AI_API_KEY')
    if not api_key:
        raise RuntimeError('AI_API_KEY not set')
    
    genai.configure(api_key=api_key)
    model = os.environ.get('GEMINI_MODEL', 'gemini-1.5-flash')
    
    try:
        resp = genai.generate_text(
            model=model,
            prompt=prompt,
            max_output_tokens=max_tokens
        )
        if hasattr(resp, 'text'):
            return resp.text
        return str(resp)
    except Exception as e:
        logger.error('Gemini API error: %s', e)
        raise RuntimeError(f'Gemini generation failed: {e}') from e


def _generate_text(prompt: str, max_tokens: int = 256) -> str:
    """Generate text using configured LLM provider."""
    provider = os.environ.get('LLM_PROVIDER', '').lower().strip()
    
    if provider == 'openai':
        return _generate_with_openai(prompt, max_tokens)
    elif provider in ('gemini', 'google', 'googleai'):
        return _generate_with_gemini(prompt, max_tokens)
    else:
        raise RuntimeError(
            'No valid LLM provider configured. Set LLM_PROVIDER to "openai" or "gemini" '
            'and ensure AI_API_KEY is set.'
        )


def _check_llm_configured() -> bool:
    """Check if LLM is properly configured."""
    provider = os.environ.get('LLM_PROVIDER', '').lower().strip()
    api_key = os.environ.get('AI_API_KEY', '').strip()
    return bool(provider and api_key)

class PlannerAgent:
    def plan(self, topic: str, level: str = "beginner") -> List[Dict]:
        lessons = [
            {"id": str(uuid.uuid4()), "title": f"Introduction to {topic}", "content": ""},
            {"id": str(uuid.uuid4()), "title": f"Core concepts of {topic}", "content": ""},
            {"id": str(uuid.uuid4()), "title": f"Examples & practice: {topic}", "content": ""},
        ]
        return lessons

class TutorAgent:
    def explain(self, lesson_title: str, level: str = "beginner") -> str:
        if _check_llm_configured():
            prompt = (f"You are a helpful tutor. Create a concise explanation for the lesson titled: '{lesson_title}'. "
                      f"Audience level: {level}. Keep it under 250 words, include one simple example.")
            try:
                out = _generate_text(prompt, max_tokens=300)
                return out if isinstance(out, str) else str(out)
            except Exception as e:
                logger.warning('LLM explanation failed: %s', e)
        # Fallback
        base = (f"{lesson_title} - Explanation (level={level}).\n"
                "This lesson covers the most important ideas, definitions, and simple examples.\n"
                "Try the practice question below to check your understanding.")
        return base

class QuizAgent:
    def generate_questions(self, lesson_title: str) -> List[Dict]:
        if _check_llm_configured():
            prompt = (f"Write 1-3 short quiz questions (short-answer) for the lesson titled: '{lesson_title}'. " 
                      "Return as plain text with each question on a new line.")
            try:
                out = _generate_text(prompt, max_tokens=200) or ''
                # split lines into questions
                qs = [line.strip() for line in out.splitlines() if line.strip()]
                res = []
                for q in qs:
                    res.append({"id": str(uuid.uuid4()), "question": q, "type": "short", "choices": []})
                if res:
                    return res
            except Exception as e:
                logger.warning('LLM quiz generation failed: %s', e)
        # Fallback simple question
        qid = str(uuid.uuid4())
        return [{"id": qid, "question": f"In one sentence, what's the key idea of '{lesson_title}'?", "type": "short", "choices": []}]

class FeedbackAgent:
    def grade(self, question: Dict, answer: str) -> Dict:
        text = (answer or '').strip()
        if not text:
            score = 0.0
            feedback = 'No answer provided. Try to write one sentence summarizing the lesson.'
        else:
            words = [w for w in text.split() if len(w) > 3]
            score = min(1.0, 0.2 * len(words))
            if score >= 0.8:
                feedback = 'Good answer — you captured the main idea. Consider adding an example next time.'
            elif score >= 0.4:
                feedback = 'Partial credit — you mentioned some concepts. Try to be more specific.'
            else:
                feedback = 'Too short or vague. Try to name one concrete concept or term from the lesson.'
        return {"score": round(score,2), "feedback": feedback}


class StudyAgent:
    """Agent for generating flashcards, hints, and summaries."""
    
    def generate_flashcard(self, lesson: Dict) -> Dict:
        """Generate a flashcard front/back pair for a lesson."""
        title = lesson.get('title', 'Concept')
        content = lesson.get('content', '')
        
        if _check_llm_configured():
            prompt = (f"Create a flashcard for studying. The lesson is titled '{title}'. "
                      f"Lesson content: {content[:200]}. "
                      f"Return exactly two lines separated by '||': first line is the front (question), "
                      f"second line is the back (answer). Be concise.")
            try:
                result = _generate_text(prompt, max_tokens=150)
                if '||' in result:
                    parts = result.split('||', 1)
                    return {
                        'id': str(uuid.uuid4()),
                        'front': parts[0].strip(),
                        'back': parts[1].strip(),
                        'lesson_id': lesson.get('id')
                    }
            except Exception as e:
                logger.warning('LLM flashcard generation failed: %s', e)
        
        # Fallback: deterministic flashcard
        first_line = (content.split('\n')[0] if content else "Key concept from lesson")[:100]
        return {
            'id': str(uuid.uuid4()),
            'front': f"Define: {title}",
            'back': first_line or f"See lesson: {title}",
            'lesson_id': lesson.get('id')
        }
    
    def generate_hint(self, question: str, level: str = "beginner") -> str:
        """Generate a hint for a quiz question."""
        if _check_llm_configured():
            prompt = (f"Generate a brief one-sentence hint for answering this question at {level} level: '{question}'. "
                      f"Do not give away the answer, just point toward the right concept.")
            try:
                hint = _generate_text(prompt, max_tokens=80)
                return hint if isinstance(hint, str) else str(hint)
            except Exception as e:
                logger.warning('LLM hint generation failed: %s', e)
        
        # Fallback: simple heuristic hint
        words = question.lower().split()
        if 'what' in words or 'define' in words:
            return "Hint: Look for a definition or key term in the lesson."
        elif 'how' in words:
            return "Hint: Think about the process or steps involved."
        elif 'why' in words:
            return "Hint: Consider the reason or purpose behind this concept."
        return "Hint: Review the lesson content carefully."
    
    def generate_summary(self, session: Dict) -> str:
        """Generate a summary of the session."""
        lessons = session.get('lessons', [])
        if not lessons:
            return "No lessons in this session."
        
        if _check_llm_configured():
            titles = ', '.join([l.get('title', 'Lesson') for l in lessons])
            prompt = (f"Summarize the following lesson topics in 3-4 sentences: {titles}. "
                      f"Make it concise and highlight the main learning points.")
            try:
                summary = _generate_text(prompt, max_tokens=200)
                return summary if isinstance(summary, str) else str(summary)
            except Exception as e:
                logger.warning('LLM summary generation failed: %s', e)
        
        # Fallback: aggregate lesson titles
        lesson_list = ', '.join([f"• {l.get('title', 'Lesson')}" for l in lessons])
        return f"Session topics covered:\n{lesson_list}"


class Coordinator:
    def __init__(self, storage):
        self.planner = PlannerAgent()
        self.tutor = TutorAgent()
        self.quiz = QuizAgent()
        self.feedback = FeedbackAgent()
        self.study = StudyAgent()
        self.storage = storage
        self._flashcard_indices = {}  # Track flashcard rotation per session

    def start_session(self, session_id: str, topic: str, level: str = "beginner"):
        session = {"id": session_id, "topic": topic, "level": level, "status": "planning", "lessons": [], "progress": 0, "created_at": time.time()}
        self.storage.save_session(session_id, session)
        lessons = self.planner.plan(topic, level)
        session["lessons"] = lessons
        session["status"] = "generating"
        self.storage.save_session(session_id, session)
        for i, lesson in enumerate(lessons):
            time.sleep(0.08)
            lesson["content"] = self.tutor.explain(lesson["title"], level)
            lesson["questions"] = self.quiz.generate_questions(lesson["title"])
            session["progress"] = int(((i+1)/len(lessons))*100)
            self.storage.save_session(session_id, session)
        session["status"] = "ready"
        session["progress"] = 100
        self.storage.save_session(session_id, session)
        return session

    def grade_answer(self, session_id: str, question_id: str, answer: str):
        session = self.storage.get_session(session_id)
        if not session:
            return None
        for lesson in session.get("lessons", []):
            for q in lesson.get("questions", []):
                if q.get("id") == question_id:
                    result = self.feedback.grade(q, answer)
                    q.setdefault("answers", []).append({"answer": answer, "result": result, "ts": time.time()})
                    self.storage.save_session(session_id, session)
                    return result
        return None
    
    def get_next_flashcard(self, session_id: str) -> Dict:
        """Get the next flashcard for a session (round-robin through lessons)."""
        session = self.storage.get_session(session_id)
        if not session:
            return {}
        lessons = session.get('lessons', [])
        if not lessons:
            return {}
        
        # Round-robin through lessons
        idx = self._flashcard_indices.get(session_id, 0) % len(lessons)
        self._flashcard_indices[session_id] = idx + 1
        
        lesson = lessons[idx]
        return self.study.generate_flashcard(lesson)
    
    def record_flashcard_review(self, session_id: str, rating: int) -> bool:
        """Record SRS review rating (0=Again, 1=Hard, 2=Good)."""
        session = self.storage.get_session(session_id)
        if not session:
            return False
        
        session.setdefault('srs', []).append({
            'rating': rating,
            'timestamp': time.time()
        })
        self.storage.save_session(session_id, session)
        return True
    
    def get_hint(self, session_id: str, question_id: str) -> str:
        """Get a hint for a specific question."""
        session = self.storage.get_session(session_id)
        if not session:
            return "Question not found."
        
        for lesson in session.get('lessons', []):
            for q in lesson.get('questions', []):
                if q.get('id') == question_id:
                    return self.study.generate_hint(q.get('question', ''), session.get('level', 'beginner'))
        return "Question not found."
    
    def get_summary(self, session_id: str) -> str:
        """Get a summary of the entire session."""
        session = self.storage.get_session(session_id)
        if not session:
            return "Session not found."
        return self.study.generate_summary(session)
