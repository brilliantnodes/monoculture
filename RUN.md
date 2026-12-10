# Rerun Monoculture

Needs Docker, Python 3.11+, about 12 GB of disk and 8 GB of RAM. No API key is needed for
the local models.

1. Studio v0.123.8 from its published images, plus Ollama and a page server:

       cd deploy
       cp /path/to/genlayer-studio/.env.example .env     # Studio's own example (tag v0.123.8)
       sed -i "s/^COMPOSE_PROFILES=.*/COMPOSE_PROFILES='ollama'/" .env
       docker compose up -d

   Two small changes let GenVM read the study's own page server (host `pages`) and
   nothing else new: `genvm-module-web.yaml` sets `always_allow_hosts: ["pages", "pages:80"]`,
   and `webdriver-ssrf.js` is the webdriver 0.0.12 guard with one early `return true` for
   the host `pages`. Everything else is Studio as published.

2. Models: `docker exec genlayer-ollama ollama pull qwen2.5:3b` (and llama3.2:3b,
   gemma2:2b, phi3.5:3.8b).

3. Python: `python3 -m venv venv && venv/bin/pip install genlayer-py==0.19.2`.

4. Validator set: `python3 tools/validators.py "qwen2.5:3b*5"` (or a comma list; a
   `dead:` prefix points that validator at a provider that does not exist).

5. Arms:

       python3 tools/sample_direct.py --samples 8 --easy-samples 4   # direct sampling
       tools/run_onchain.sh                                           # on chain
       tools/run_outage.sh                                            # provider outage
       python3 tools/analyse_mono.py                                  # summary

Hosted models: `tools/validators.py heuristai:meta-llama/llama-3.3-70b-instruct,...`
with the provider's key in the environment variable Studio names (see the script).
