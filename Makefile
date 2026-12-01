PORT ?= 8742

# Chrome or Chromium binary that prints the PDF. GitHub's ubuntu runners ship google-chrome.
ifeq ($(shell uname -s),Darwin)
CHROME ?= /Applications/Google Chrome.app/Contents/MacOS/Google Chrome
else
CHROME ?= google-chrome
endif

.PHONY: serve docs

serve:
	uv run mkdocs serve --dev-addr 127.0.0.1:$(PORT)

# Build the docs and print the print page to site/assets/site.pdf (path_to_pdf in mkdocs.yml).
# --virtual-time-budget lets the page's scripts (table of contents, charts) finish before printing.
docs:
	uv run mkdocs build --strict
	mkdir -p site/assets
	"$(CHROME)" --headless --no-sandbox --disable-gpu --no-pdf-header-footer \
		--generate-pdf-document-outline --virtual-time-budget=10000 \
		--print-to-pdf="$(CURDIR)/site/assets/site.pdf" "file://$(CURDIR)/site/print_page.html"
	@# Chrome can exit 0 without writing the PDF; fail instead of deploying a broken PDF button.
	test -s site/assets/site.pdf
