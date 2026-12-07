import io
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
from llm import LLMError, validate_refinement


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv('LLM_API_KEY', raising=False)
    return create_app({'TESTING': True}).test_client()


def test_plan_preserves_evidence_and_does_not_make_optional_work_mandatory(client):
    brief = ('Build a Flask app. Include screenshots. An account system is optional. '
             'Do not collect personal data. Submit your repository link. '
             'Deadline: 15 January 2027 at 23:59, Europe/Helsinki.')
    result = client.post('/api/plan', json={'brief': brief, 'minutes': 120}).get_json()
    source = {s['id']: s['text'] for s in result['sources']}
    for group in ('tasks', 'deadlines', 'submission', 'constraints'):
        assert all(item['text'] == source[item['source_id']] for item in result[group])
    assert not any('optional' in t['text'] or 'Do not' in t['text'] for t in result['tasks'])
    assert len(result['constraints']) == 2
    assert result['deadlines'][0]['text'].endswith('Europe/Helsinki.')
    assert sum(block['minutes'] for block in result['schedule']) == 120


def test_missing_deadline_is_not_invented(client):
    result = client.post('/api/plan', json={'brief': 'Write a short report comparing two database systems.'}).get_json()
    assert result['deadlines'] == []
    assert any('No explicit deadline' in q for q in result['questions'])


@pytest.mark.parametrize('body', [None, [], {'brief': 'short'}, {'brief': 'x' * 12001},
    {'brief': 123}, {'brief': 'Create a useful application for students.', 'minutes': True},
    {'brief': 'Create a useful application for students.', 'minutes': 0},
    {'brief': 'Create a useful application for students.', 'engine': 'fake'}])
def test_bad_input_returns_json_error(client, body):
    response = client.post('/api/plan', data=json.dumps(body), content_type='application/json')
    assert response.status_code == 400
    assert response.get_json()['error']


def test_non_json_and_oversized_requests(client):
    assert client.post('/api/plan', data='hello').status_code == 415
    assert client.post('/api/plan', data='x' * 70000, content_type='application/json').status_code == 413


def test_local_mode_never_calls_an_external_provider(client):
    with patch('urllib.request.urlopen', side_effect=AssertionError('External request')):
        response = client.post('/api/plan', json={'brief': 'Build a web application and include a README.'})
    assert response.status_code == 200
    assert response.get_json()['engine'] == 'local'


def test_missing_key_and_failed_provider_are_explicit(client, monkeypatch):
    body = {'brief': 'Build a web application and include a README.', 'engine': 'llm'}
    assert client.post('/api/plan', json=body).status_code == 409
    monkeypatch.setenv('LLM_API_KEY', 'test-only-not-a-real-key')
    with patch('app.refine_with_llm', side_effect=LLMError('bad provider')):
        response = client.post('/api/plan', json=body)
    assert response.status_code == 200
    assert response.get_json()['engine'] == 'local'
    assert 'could not' in response.get_json()['notice']


def test_model_cannot_cite_invented_or_modified_evidence():
    sources = [{'id': 'S1', 'text': 'Build a Flask application.'}]
    with pytest.raises(LLMError):
        validate_refinement({'summary': 'A plan', 'tasks': [{'source_id': 'S9', 'quote': 'Pay a fee.'}]}, sources)
    with pytest.raises(LLMError):
        validate_refinement({'summary': 'A plan', 'tasks': [{'source_id': 'S1', 'quote': 'Build a React application.'}]}, sources)


def test_optional_provider_adapter_validates_a_stubbed_response(client, monkeypatch):
    monkeypatch.setenv('LLM_API_KEY', 'test-only-not-a-real-key')
    brief = 'Build a Flask application for university students.'
    payload = {'summary': 'Build the application described in the brief.',
               'tasks': [{'source_id': 'S1', 'quote': brief}]}
    response = io.BytesIO(json.dumps({'choices': [{'message': {'content': json.dumps(payload)}}]}).encode())
    with patch('urllib.request.urlopen', return_value=response):
        result = client.post('/api/plan', json={'brief': brief, 'engine': 'llm'}).get_json()
    assert result['engine'] == 'llm'
    assert result['tasks'][0]['text'] == brief
