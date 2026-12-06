run:
	docker build -t voiceguard . && docker run --rm -v "$(PWD)/output:/app/output" voiceguard
test:
	docker build -t voiceguard . && docker run --rm voiceguard pytest -q
bench:
	docker build -t voiceguard . && docker run --rm voiceguard python benchmarks/bench_pipeline.py 5000
