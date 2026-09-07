"""Local configuration. Environment variables take precedence over .env."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for line in (ROOT / '.env').read_text(encoding='utf-8').splitlines() if (ROOT / '.env').exists() else []:
    line = line.strip()
    if line and not line.startswith('#') and '=' in line:
        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

def number(name, default, minimum=0.1):
    value = float(os.getenv(name, default))
    if not minimum <= value < float('inf'):
        raise ValueError(f'Invalid {name}')
    return value

STALE_SECONDS = number('BLISTER_STALE_SECONDS', '5')
POLL_SECONDS = number('BLISTER_POLL_SECONDS', '1')
OLLAMA_MODEL = os.getenv('BLISTER_OLLAMA_MODEL', 'qwen2.5:1.5b')
OLLAMA_URL = os.getenv('BLISTER_OLLAMA_URL', 'http://127.0.0.1:11434/api/generate')
