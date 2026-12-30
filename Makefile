.PHONY: help site site-watch agents guards

.DEFAULT_GOAL := help

SCRIPTS := .github/scripts

# ── site (noahhyden.com) ─────────────────────────────────────────────────────

apps/site/node_modules: apps/site/package-lock.json
	cd apps/site && npm ci
	@touch $@

site: apps/site/node_modules ## Build noahhyden.com into apps/site/dist.
	cd apps/site && npm run build

site-watch: apps/site/node_modules ## Rebuild the site on every change under apps/site/src.
	cd apps/site && npm run serve

# ── repo ─────────────────────────────────────────────────────────────────────

agents: ## Regenerate every AGENTS.md from its AGENTS.d/.
	python3 $(SCRIPTS)/gen_agents_md.py --write

guards: agents ## Run every guard the required `PR guards` check runs.
	python3 $(SCRIPTS)/check_agents_rule_length.py
	python3 $(SCRIPTS)/check_agents_rule_numbering.py
	python3 $(SCRIPTS)/check_one_line_comments.py
	python3 $(SCRIPTS)/check_no_emoji_emdash.py
	uv run --no-project --with pyyaml python $(SCRIPTS)/dir_readme.py check
	uvx ruff@0.17.8 check .
	uvx ruff@0.17.8 format --check .
	uv run --no-project --with pytest --with pyyaml python -m pytest $(SCRIPTS) -q

help: ## Show this help.
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z0-9_-]+:.*?## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
