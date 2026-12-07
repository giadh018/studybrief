"""Local extractive NLP. No trained generative model or fake model responses.

TF-IDF ranks source sentences against task-related concepts. Transparent rules
identify actions and due-date statements. Every extracted item retains its source.
"""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ACTION = re.compile(r'\b(build|create|implement|develop|write|submit|include|show|design|test|demonstrate|prepare|present|document|explain|analyse|analyze|compare|evaluate|deploy|upload|attach|use|must|should|required|need to|deliver)\b', re.I)
DELIVERY = re.compile(r'\b(submit|upload|attach|deliver|hand in|turn in)\b', re.I)
DUE = re.compile(r'\b(deadline|due|submit by|submission date|no later than)\b', re.I)
NEGATED = re.compile(r"\b(no|not|never|optional|do not|don't|must not|not required|not necessary|need not)\b", re.I)
QUERY = 'assignment requirement deliverable build create implement submit report code repository test presentation documentation include'


def split_source(text):
    """Preserve literal source text; IDs are stable within this analysis."""
    chunks = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # Sentence boundaries without breaking decimals, version numbers or URLs.
        chunks.extend(s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-Z])', line) if s.strip())
    return [{'id': f'S{i+1}', 'text': value} for i, value in enumerate(chunks)]


def relevance_scores(sources):
    try:
        vectors = TfidfVectorizer(stop_words='english', ngram_range=(1, 2)).fit_transform(
            [QUERY] + [s['text'] for s in sources]
        )
        return cosine_similarity(vectors[1:], vectors[:1]).ravel().tolist()
    except ValueError:
        return [0.0] * len(sources)


def item(source):
    return {'text': source['text'], 'source_id': source['id']}


def build_plan(sources, minutes):
    scores = relevance_scores(sources)
    due = [item(s) for s in sources if DUE.search(s['text'])]
    constraints = [item(s) for s in sources if NEGATED.search(s['text'])]
    candidates = [(i, s, scores[i]) for i, s in enumerate(sources)
                  if ACTION.search(s['text']) and not DUE.search(s['text'])
                  and not NEGATED.search(s['text'])]
    # Rank for selection, then preserve source order for a predictable checklist.
    selected = sorted(sorted(candidates, key=lambda x: -x[2])[:8], key=lambda x: x[0])
    tasks = [item(s) for _, s, _ in selected]
    delivery = [item(s) for s in sources if DELIVERY.search(s['text']) and not NEGATED.search(s['text'])]
    questions = []
    if not due:
        questions.append('No explicit deadline statement was detected. Confirm the date, time and time zone with the teacher.')
    if not delivery:
        questions.append('No clear submission instruction was detected. Confirm the format and submission channel.')
    if len(candidates) > 8:
        questions.append('Only eight action statements are shown. Review the full brief for additional requirements.')
    if not tasks:
        questions.append('No clear action statements were detected. Read the brief and add your own checklist.')
    questions.append('Confirm unclear scope, assessment criteria and permitted use of AI before starting.')
    # This schedule is a suggestion, never a course requirement or completion claim.
    review = max(5, round(minutes * 0.15))
    checking = max(5, round(minutes * 0.20))
    work = minutes - review - checking
    schedule = [
        {'title': 'Read & clarify', 'minutes': review, 'detail': 'Check the source statements and resolve missing information.'},
        {'title': 'Build & document', 'minutes': work, 'detail': 'Work through the checklist. Adjust this block to the task complexity.'},
        {'title': 'Review & submit', 'minutes': checking, 'detail': 'Test the work, compare it with the original brief, then check submission.'},
    ]
    return {
        'engine': 'local', 'engine_label': 'Local NLP',
        'summary': 'A first-pass checklist extracted from your brief. Check each item against the original instructions.',
        'tasks': tasks, 'constraints': constraints, 'deadlines': due,
        'submission': delivery, 'questions': questions, 'sources': sources,
        'schedule': schedule, 'budget': minutes,
        'notice': 'Local mode uses TF-IDF sentence ranking and explicit rules. It is not an LLM and may miss context or requirements.',
    }
