import subprocess
import os

HOLEHE_VENV = "/home/nate/.gemini/antigravity/scratch/holehe_repo/venv/bin/python3"
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
RESIDENTIAL_PROXY = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"
TARGET_SITES = "office365,hubspot,eventbrite,zoho,wordpress,amazon,adobe,lastpass,twitter,instagram,snapchat,github,docker"
email = "nate@monumetric.com"

env = os.environ.copy()
env["HOLEHE_PROXY"] = RESIDENTIAL_PROXY

cmd = [HOLEHE_VENV, "-c", "import holehe.core; holehe.core.main()", 
       "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit",
       "--sites", TARGET_SITES, email]

print(f"Running: {' '.join(cmd)}")
try:
    result = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=HOLEHE_REPO_DIR, timeout=30)
    print(f"Return code: {result.returncode}")
    print(f"Stdout: {result.stdout}")
    print(f"Stderr: {result.stderr}")
except Exception as e:
    print(f"Error: {e}")
