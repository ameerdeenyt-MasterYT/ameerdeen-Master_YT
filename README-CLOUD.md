# Cloud setup (videos made while the Mac is off)

The file `.github/workflows/studio.yml` lets GitHub run the studio for free on their computers.
You need a free GitHub account and about 15 minutes.

## 1. Make a GitHub account
Go to https://github.com/signup and make a free account.

## 2. Install GitHub Desktop and publish this folder
1. Install GitHub Desktop from https://desktop.github.com and sign in.
2. Click **File → Add Local Repository** (or "Add Existing Repository").
3. Choose this project folder:
   `.../.config/freebuff-desktop/local-projects/be1ba01c-ba7f-4a07-96f3-ee4482c4e71c`
4. Click **Publish repository**.
5. Name it `master-yt-studio`.
6. **Uncheck "Keep this code private"** so it is public. Public repositories get free
   GitHub Actions minutes with no monthly limit. Your keys are NOT in the code; they go
   in GitHub Secrets in step 4.

## 3. Turn on Actions
On the GitHub website, open your new repository → **Settings → Actions → General**.
Make sure **Allow all actions and reusable workflows** is selected.

## 4. Add 3 secret values
On the GitHub website, open your repository → **Settings → Secrets and variables → Actions**
→ **New repository secret**. Add these three secrets:

| Secret name | Value (copy the whole file content, nothing else) |
| --- | --- |
| `AGNES_API_KEY` | Only the key after `AGNES_API_KEY=` in the `.env` file |
| `YOUTUBE_CLIENT_SECRET` | The full content of `client_secret.json` |
| `YOUTUBE_TOKEN` | The full content of `token.json` |

To open those files: in Freebuff, open the file in the side panel, or run in Terminal:
`open -a TextEdit "/path/to/project/.env"` (same for `client_secret.json` and `token.json`).
Never paste these values in the chat.

## 5. Keep the YouTube login alive
The YouTube login token (in `token.json`) stops working after about 7 days while your
Google Cloud OAuth app is in **Testing** mode.
1. Open https://console.cloud.google.com → **APIs & Services → OAuth consent screen**.
2. Click **Publish app** (move to **In production**).
3. Do not delete the token file. If YouTube uploads fail later with a login error, run
   `python3 channel.py auth` once on a Mac and update the `YOUTUBE_TOKEN` secret.

## 6. Switch over (do this only when I say it is ready)
When you tell me the repository and secrets are ready, I will:
- stop the Mac timer jobs so only the cloud posts (no double uploads),
- start a test run of the workflow on GitHub,
- check that a video is made and scheduled.

After that, your Mac can be off and the videos still go up at
06:00, 09:00, 12:00, 15:00 and 18:00 PST.

## Good to know
- GitHub scheduled runs can start 5–20 minutes late. That is normal and fine.
- To change the schedule or settings later, edit `settings.json` / `config.json` in the
  GitHub repository (or on the Mac and push with GitHub Desktop).
- Do not keep both the Mac timer jobs and the GitHub workflow on at the same time.
