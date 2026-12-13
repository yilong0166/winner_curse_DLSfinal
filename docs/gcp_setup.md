# GCP Setup for SWE-bench Experiments

How to get a Linux VM with Docker on Google Cloud for running SWE-bench rollouts. Takes about 30 minutes, plus waiting time for the quota request.

LLM calls go to the class endpoint and cost nothing; the only cost is the VM itself.

## 1. Sign up and get the $300 free credit (~10 min)

- Go to https://cloud.google.com/free and click "Get started for free".
- **Sign in with a personal Gmail account.** University Google accounts are often blocked from using GCP.
- Enter a credit card. It is only used for identity verification and is not charged.
- The $300 credit is valid for 90 days.

## 2. Upgrade to a paid account (removes the 8 vCPU limit)

- Free-trial accounts can run at most 8 vCPUs at once.
- Click "Activate full account" in the banner at the top of the console.
- The remaining credit is kept. Your card is only charged after the credit runs out, so do step 3 right away.

## 3. Set budget alerts (avoid surprise charges)

- Billing → Budgets & alerts → Create budget.
- Set email alerts at $50, $100, and $200.

## 4. Check the CPU quota (do this early; it is the most common blocker)

- IAM & Admin → Quotas, search for `CPUs`, and check the limit for region `us-central1`.
- If it is below 32, click "Edit quota" and request 32. Reason: "course research project". Approval usually takes minutes to a day.

## 5. Create the VM

Compute Engine → VM instances → Create instance:

| Setting | Value |
|---|---|
| Region | `us-central1` (Iowa, close to Chicago) |
| Machine type | `n2-standard-16` (start here; can be resized to `n2-standard-32` later) |
| Boot disk | Ubuntu 22.04 LTS, Balanced persistent disk, **500 GB** |

Click Create.

## 6. SSH in and install Docker

Click "SSH" next to the VM in the list to open a terminal in the browser, then:

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # log out and back in once so docker works without sudo
```

## 7. Check that the VM can reach the class endpoint

The endpoint may only accept connections from the campus network, so test this before anything else:

```bash
export CLASS_API_BASE=...  # ask the team for the URL and key; do not commit them
export CLASS_API_KEY=...
curl -s $CLASS_API_BASE/models -H "Authorization: Bearer $CLASS_API_KEY" | head -c 200
```

If it prints a list of models, you are good.

## 8. Stop the VM when not in use

Click "Stop" in the VM list. A stopped VM only bills for the disk (~$1.7/day).

## Cost estimate

| Item | Price (on-demand) |
|---|---|
| 32 vCPU / 128 GB (`n2-standard-32`) | ~$1.5 / hour |
| 16 vCPU / 64 GB (`n2-standard-16`) | ~$0.8 / hour |
| 500 GB disk | ~$1.7 / day (charged even when stopped) |

| Usage pattern | Running time | Cost |
|---|---|---|
| Only on while running experiments | ~4 days | **~$150** |
| Left on until 2026-12-10 | 9 days | ~$330 |
| Spot instances (60–70% cheaper, may be preempted; code must resume from checkpoints) | ~4 days | ~$50–60 |

With the $300 free credit, the first pattern is most likely **$0** out of pocket.

The bottleneck may be the shared class endpoint rather than CPU, so start with 16 cores for the pilot and scale up only if needed.
