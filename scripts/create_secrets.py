import os
import subprocess
from dotenv import dotenv_values

env_path = os.path.join(os.path.dirname(__file__), "../backend/.env")
env_vals = dotenv_values(env_path)

project = "gdp-event-uv2r7w"
openrouter_key = env_vals.get("OPENROUTER_API_KEY", "")
supabase_key = env_vals.get("SUPABASE_SERVICE_ROLE_KEY", "")

def create_secret(name: str, payload: str):
    if not payload:
        print(f"Skipping {name}: empty payload")
        return
    # Check if secret exists
    check = subprocess.run(
        ["gcloud", "secrets", "describe", name, f"--project={project}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    if check.returncode != 0:
        print(f"Creating secret {name}...")
        subprocess.run(
            ["gcloud", "secrets", "create", name, "--replication-policy=automatic", f"--project={project}"],
            check=True
        )
    # Add secret version
    print(f"Adding secret version for {name}...")
    subprocess.run(
        ["gcloud", "secrets", "versions", "add", name, "--data-file=-", f"--project={project}"],
        input=payload.encode("utf-8"),
        check=True
    )
    print(f"Secret {name} ready.")

create_secret("OPENROUTER_API_KEY", openrouter_key)
create_secret("SUPABASE_SERVICE_ROLE_KEY", supabase_key)
