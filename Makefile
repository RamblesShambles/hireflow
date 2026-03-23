.PHONY: install run test lint clean serve info

install:
	pip install -r requirements.txt

run:
	python -m src.main run

serve:
	python -m src.main serve

test:
	python -m pytest tests/ -v

lint:
	python -m py_compile src/main.py
	python -m py_compile src/config.py
	python -m py_compile src/utils/logger.py
	python -m py_compile src/utils/retry.py
	python -m py_compile src/utils/rate_limiter.py
	python -m py_compile src/core/database.py
	python -m py_compile src/models/__init__.py
	python -m py_compile src/models/user.py
	python -m py_compile src/models/job.py
	python -m py_compile src/models/candidate.py
	python -m py_compile src/models/application.py
	python -m py_compile src/models/interview.py
	python -m py_compile src/models/scorecard.py
	python -m py_compile src/models/resume.py
	python -m py_compile src/api/__init__.py
	python -m py_compile src/api/schemas.py
	python -m py_compile src/api/interviews.py
	python -m py_compile src/api/analytics.py
	python -m py_compile src/api/dashboard.py
	python -m py_compile src/api/seed.py
	python -m py_compile src/services/candidate_service.py
	python -m py_compile src/services/interview_service.py
	python -m py_compile src/services/scorecard_service.py
	python -m py_compile src/services/analytics.py

info:
	python -m src.main info

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
