#!/bin/bash
# Copy code (and .env) from this repo to ~/rsi on the GCP VM.
cd "$(dirname "$0")/.."
COPYFILE_DISABLE=1 tar --no-xattrs -czf - --exclude='__pycache__' src scripts requirements.txt .env data 2>/dev/null | \
  gcloud compute ssh swebench-vm --project=rsi-swebench-g8 --zone=us-central1-a --quiet \
  --command='mkdir -p ~/rsi && tar xzf - -C ~/rsi && echo synced'
