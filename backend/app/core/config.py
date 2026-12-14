import os
from pathlib import Path
from dotenv import load_dotenv
from functools import lru_cache

# Load environment variables from CWD .env or backend/.env
load_dotenv()
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

class Settings:
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_NOT_SET")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "YOUR_GROQ_API_KEY_NOT_SET")

    # Primary chat model - Flash Lite avoids the 30s+ reasoning latency of
    # gemini-flash-latest while keeping tool calling and multilingual support.
    GEMINI_CHAT_MODEL: str = os.getenv("GEMINI_CHAT_MODEL", "models/gemini-flash-lite-latest")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    # Secondary/fallback chat model, tried when the primary model
    # (chat_agent.ChatAgent.gemini_model_name) is rate-limited or its daily
    # quota is exhausted. Pick a model with a much higher RPD (requests/day)
    # from Google AI Studio's rate-limits page - on the free tier, "Flash
    # Lite" generations tend to carry a far higher daily cap than full
    # "Flash" models. Get the exact API model id (not just the display name
    # shown in the console) by running `python backend/scripts/list_models.py`.
    GEMINI_FALLBACK_MODEL: str = os.getenv("GEMINI_FALLBACK_MODEL", "models/gemini-flash-lite-latest")

    # Optional third tier: a safety-net model with an even bigger daily
    # quota (e.g. an open Gemma model), tried only if BOTH the primary and
    # GEMINI_FALLBACK_MODEL above are exhausted. Leave blank to disable.
    GEMINI_SAFETY_NET_MODEL: str = os.getenv("GEMINI_SAFETY_NET_MODEL", "")
    OPENWEATHER_API_KEY: str = os.getenv("OPENWEATHER_API_KEY", "")
    # NOTE: Live market prices (market_scraper.py) call agmarknet.gov.in's
    # public dashboard-data API directly - no API key is required.

    # Upstash Redis (free tier) - used to persist the daily price snapshot
    # log across deploys/restarts. Render's filesystem is ephemeral (a
    # redeploy, or a free-tier service waking from sleep, wipes local disk
    # changes), so a local JSON file alone can't survive there. If these are
    # unset, market_scraper.py falls back to a local file - fine for local
    # dev, NOT fine for production on Render without them set.
    UPSTASH_REDIS_REST_URL: str = os.getenv("UPSTASH_REDIS_REST_URL", "")
    UPSTASH_REDIS_REST_TOKEN: str = os.getenv("UPSTASH_REDIS_REST_TOKEN", "")

    # Upstash Vector (separate product/index from Upstash Redis above) -
    # holds the cleaned Kisan Call Centre Q&A archive for RAG grounding of
    # the chat assistant's general farming-advice answers. Create the index
    # in the Upstash console with a built-in embedding model attached (e.g.
    # mxbai-embed-large-v1) so ingestion/query can pass raw text and let
    # Upstash handle embedding - no separate embedding API needed. If unset,
    # the chat agent simply skips KCC-archive grounding.
    UPSTASH_VECTOR_REST_URL: str = os.getenv("UPSTASH_VECTOR_REST_URL", "")
    UPSTASH_VECTOR_REST_TOKEN: str = os.getenv("UPSTASH_VECTOR_REST_TOKEN", "")


    # Shared secret for the /market/cron/refresh-snapshot endpoint. This lets
    # an external scheduler (GitHub Actions, Vercel Cron, cron-job.org, etc.)
    # trigger the daily Agmarknet snapshot write without depending on a real
    # visitor loading the site. Set this to a long random string in Render's
    # env vars and give the same value to whatever scheduler you use.
    CRON_SECRET: str = os.getenv("CRON_SECRET", "")
    # Add other settings if needed
    PROJECT_NAME: str = "CropIQ Backend"
    MAX_FILE_SIZE_MB: int = 5 # Max file size in Megabytes for uploads


# Use lru_cache to load settings only once
@lru_cache
def get_settings() -> Settings:
    return Settings()

