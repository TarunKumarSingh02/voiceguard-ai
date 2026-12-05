.PHONY: run test benchmark
run:
	python -m src.cli demo
test:
	python -m unittest discover -s tests -v
benchmark:
	python -m src.cli benchmark --count 100000
