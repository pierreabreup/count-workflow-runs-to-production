import json
import os
import urllib.request
import urllib.error

# using https://github.com/pierreabreup/count-workflow-runs-to-production as a reference:
TOKEN = os.environ.get("GITHUB_TOKEN")
OWNER = "pierreabreup"
REPO = "count-workflow-runs-to-production"
WORKFLOW = "main.yml" #name of workflowfile in .github/workflows folder
TARGET = "promote image to production" #name of deploy to production workflow step

# Date range filter
START_DATE = "2026-11-01"
END_DATE = "2026-12-31"

HOST = "api." + "github.com"
BASE_URL = f"https://{HOST}/repos/{OWNER}/{REPO}"

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

def build_initial_url():
    url = f"{BASE_URL}/actions/workflows/{WORKFLOW}/runs?per_page=100"
    if START_DATE and END_DATE:
        url += f"&created={START_DATE}..{END_DATE}"
    elif START_DATE:
        url += f"&created=>={START_DATE}"
    elif END_DATE:
        url += f"&created=<={END_DATE}"
    return url

def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode())
        link_header = resp.headers.get("Link", "")
        next_url = None
        for part in link_header.split(","):
            if 'rel="next"' in part:
                next_url = part.split(";")[0].strip().strip("<>")
        return data, next_url

def main():
    url = build_initial_url()
    total_runs = 0
    promoted_count = 0

    print(f"Fetching workflow runs ({START_DATE or 'beginning'} to {END_DATE or 'now'})...")

    while url:
        data, url = fetch_json(url)
        runs = data.get("workflow_runs", [])
        total_runs += len(runs)

        for run in runs:
            if run.get("conclusion") in ["skipped", "cancelled"]:
                continue

            jobs_data, _ = fetch_json(run["jobs_url"])
            for job in jobs_data.get("jobs", []):
                job_name = job.get("name", "").lower()
                job_conclusion = job.get("conclusion")

                if TARGET in job_name and job_conclusion in ["success", "failure"]:
                    promoted_count += 1
                    print(f"[{promoted_count}] Run #{run['run_number']} | {run['created_at']} | Status: {job_conclusion} | {run['html_url']}")
                    break

    print("-" * 50)
    print(f"Total workflow runs scanned in range: {total_runs}")
    print(f"Times '{TARGET}' actually ran: {promoted_count}")

if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.read().decode()}")
