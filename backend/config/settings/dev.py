from .base import *  # noqa: F401,F403

DEBUG = True

# Convenient local defaults; still overridable via .env
ALLOWED_HOSTS = ["*"]

# In local dev without S3 configured, uploaded proof goes to MEDIA_ROOT.
