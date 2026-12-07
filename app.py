"""StudyBrief: a small, source-grounded assignment planning prototype."""
import os

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from planner import build_plan, split_source
from llm import refine_with_llm, LLMError


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=64 * 1024)
    if test_config:
        app.config.update(test_config)

    @app.after_request
    def secure_response(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        return response

    @app.get('/')
    def index():
        return render_template('index.html', llm_available=bool(os.getenv('LLM_API_KEY')))

    @app.post('/api/plan')
    def plan():
        if not request.is_json:
            return jsonify(error='Send a JSON request.'), 415
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error='The request must be a JSON object.'), 400
        text = data.get('brief')
        minutes = data.get('minutes', 120)
        engine = data.get('engine', 'local')
        if not isinstance(text, str) or not 30 <= len(text.strip()) <= 12000:
            return jsonify(error='Paste between 30 and 12,000 characters of assignment instructions.'), 400
        if type(minutes) is not int or not 30 <= minutes <= 1440:
            return jsonify(error='Choose a time budget between 30 and 1,440 whole minutes.'), 400
        if engine not in ('local', 'llm'):
            return jsonify(error='Choose a supported analysis mode.'), 400
        sources = split_source(text)
        if not sources or len(sources) > 160:
            return jsonify(error='Use between 1 and 160 instruction sentences or lines.'), 400
        result = build_plan(sources, minutes)
        if engine == 'llm':
            if not os.getenv('LLM_API_KEY'):
                return jsonify(error='LLM mode is not configured. Choose Local NLP to continue without a key.'), 409
            try:
                result = refine_with_llm(result)
            except LLMError:
                # Keep the working local result; never imply that the LLM succeeded.
                result['notice'] = 'The LLM could not return a valid response. Showing Local NLP results instead.'
        return jsonify(result)

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return jsonify(error='This request is too large. Paste a shorter assignment brief.'), 413

    return app


app = create_app()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
