.PHONY: serve

PORT ?= 8742

serve:
	uv run mkdocs serve --dev-addr 127.0.0.1:$(PORT)
