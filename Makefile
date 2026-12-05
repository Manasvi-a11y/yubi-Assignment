.PHONY: run test docker
run:
	python -m src.main
test:
	python -m pytest -q
docker:
	docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine
