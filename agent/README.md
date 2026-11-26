# AutoApply AI - Autonomous AI Agent Layer

The AI Agent contains all autonomous intelligence for job discovery, description analysis, resume parsing, relevance scoring, and anti-bot browser automation.

## Directory Structure

```text
agent/
├── job_discovery/               # Platform scrapers (Naukri, LinkedIn, Indeed, Shine, Foundit, Instahyre)
├── job_analysis/                # Heuristic and LLM relevance filters
├── resume_parser/               # Resume file parsing (PDF, DOCX, TXT)
├── resume_matching/             # Groq LLM match scoring & ATS evaluation
├── application/                 # Stealth Playwright form-filler and application bot
├── browser_automation/          # Anti-bot detection avoidance & persistent sessions
├── workflows/                   # 24/7 autonomous scheduling and retry loops
├── tools/                       # Licensing, telemetry, and Excel exporters
├── memory/                      # Context store and job state tracking
├── config/                      # YAML configuration schemas and defaults
└── main.py                      # Standalone CLI entrypoint for the agent
```

## Running the Agent via CLI

```bash
# Execute autonomous cycle (scrape -> rank -> apply)
python -m agent.main run

# Scrape jobs from specific platforms
python -m agent.main scrape --sites naukri,linkedin

# Score unranked jobs using Groq LLM
python -m agent.main rank

# Apply to matched jobs
python -m agent.main apply

# Interactive authentication login for platforms
python -m agent.main login --site linkedin

# Print database statistics summary table
python -m agent.main summary

# Export tracked jobs to Excel
python -m agent.main export
```
