"""
Test configuration with environment variable support
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Configuration
API_HOST = os.getenv("API_HOST", "localhost")
API_PORT = os.getenv("API_PORT", "8000")
API_URL = f"http://{API_HOST}:{API_PORT}"

# Test Configuration
TEST_TIMEOUT = int(os.getenv("TEST_TIMEOUT", "180"))  # seconds
TEST_RETRY_ATTEMPTS = int(os.getenv("TEST_RETRY_ATTEMPTS", "3"))

# Cache Configuration
CACHE_ENABLED = os.getenv("CACHE_ENABLED", "true").lower() == "true"
CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))
CACHE_SIMILARITY_THRESHOLD = float(os.getenv("CACHE_SIMILARITY_THRESHOLD", "0.95"))

# Expected Performance Thresholds
EXPECTED_CACHE_HIT_TIME_MS = 100  # Cache hits should be under 100ms
EXPECTED_CACHE_MISS_TIME_S = 30   # Cache misses can take up to 30s
EXPECTED_MIN_SPEEDUP = 5.0         # Minimum speedup for cached queries
