# cmsc-35200-team-project-proposal-group-8
## Experiment server (GCP)

VM `swebench-vm` in project `rsi-swebench-g8`, zone `us-central1-a`. Setup steps: `docs/gcp_setup.md`.

```bash
# SSH into the server
gcloud compute ssh swebench-vm --project=rsi-swebench-g8 --zone=us-central1-a

# Stop it when not in use (only the disk is billed while stopped)
gcloud compute instances stop swebench-vm --project=rsi-swebench-g8 --zone=us-central1-a

# Start it again
gcloud compute instances start swebench-vm --project=rsi-swebench-g8 --zone=us-central1-a
```
