# Generated documents. The Markdown under docs/ is the source; these
# targets rebuild what is derived from it.

PY = .venv/bin/python
DOCS = README.md docs/scenarios.md docs/reference/reading-a-scenario.md \
       docs/verdicts.md docs/running.md docs/reference/scenario-format.md \
       docs/reference/controllers.md docs/test-station-protocol.md docs/reference/output-formats.md \
       docs/reference/coverage.md \
       docs/reference/clause-index.md
PDF = docs/decoder-railcom-scenarios.pdf
CATALOGUE = docs/reference/catalogue.md
CATALOGUE_PDF = docs/decoder-railcom-scenario-catalogue.pdf
TODAY := $(shell date +%Y-%m-%d)

# Pandoc options shared by both PDFs: A4, wrapped code blocks, smaller
# tables. The page header (HEADER) holds the source file and the date.
PANDOC = pandoc --from markdown-tex_math_dollars-raw_tex --to pdf --pdf-engine=xelatex \
	  -V geometry:a4paper -V geometry:margin=18mm \
	  -V fontsize=10pt -V colorlinks=true \
	  -V header-includes='\usepackage{fvextra}\fvset{breaklines,breakanywhere,breaknonspaceingroup}' \
	  -V header-includes='\usepackage{etoolbox}\AtBeginEnvironment{longtable}{\small}' \
	  --metadata date="$(TODAY)"
HEADER = -V header-includes='\usepackage{fancyhdr}\pagestyle{fancy}\fancyhf{}\newcommand{\docsource}{}\fancyhead[L]{\texttt{\docsource}}\fancyhead[R]{$(TODAY)}\fancyfoot[C]{\thepage}'

# The Markdown files given, one after another, each on a new page and
# each preceded by a LaTeX block that puts its path in the page header,
# so every page of a PDF says which source file it came from.
sources = { for f in $(1); do printf '\n```{=latex}\n\\clearpage\\renewcommand{\\docsource}{\\detokenize{%s}}\n```\n\n' "$$f"; cat "$$f"; done; }

.PHONY: generated pdf check

# The two files generated from the scenario files.
generated:
	$(PY) -m decoder_railcom.clause_index
	$(PY) -m decoder_railcom.catalogue

# Two PDFs for reading offline or on paper: the README with the docs,
# and the scenario catalogue on its own. Neither is committed
# (.gitignore); build them when a paper copy is wanted.
# Needs pandoc and xelatex (TeX Live or MacTeX).
pdf: generated
	$(call sources,$(DOCS)) | $(PANDOC) --toc --toc-depth=2 $(HEADER) \
	  --metadata title="Decoder RailCom Scenarios" -o $(PDF)
	@echo "$(PDF)"
	$(call sources,$(CATALOGUE)) | $(PANDOC) --toc --toc-depth=2 $(HEADER) \
	  --metadata title="Decoder RailCom Scenario Catalogue" -o $(CATALOGUE_PDF)
	@echo "$(CATALOGUE_PDF)"

# The full quality gate (AGENTS.md, "Quality Checks").
check:
	.venv/bin/ruff format --check src tests run_scenarios.py
	.venv/bin/ruff check src tests run_scenarios.py
	.venv/bin/mypy src tests run_scenarios.py
	.venv/bin/pytest -q
	.venv/bin/decoder-railcom --check scenarios/
