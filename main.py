"""
main.py: Entry point for orchestrating Dockerfile creation, build, and push operations.
"""

from scripts import dockerfile_creation, build_and_push
import os

EXCEL_PATH = "scripts/k8s_accelerator_input.xlsx"
OUTPUT_DIR = "scripts/output"
AWS_ACCOUNT_ID = "088585194665"
REGION = "ap-south-1"

def main():
    # Step 1: Create Dockerfiles for all apps
    dockerfile_creation.create_dockerfiles_for_all_apps(EXCEL_PATH, OUTPUT_DIR)

    # Step 2: Build and push images for each app
    # For demonstration, assume app folders are named app_1, app_2, ...
    app_folders = [d for d in os.listdir(OUTPUT_DIR) if d.startswith("app_") and os.path.isdir(os.path.join(OUTPUT_DIR, d))]
    for app_name in app_folders:
        app_folder = os.path.join(OUTPUT_DIR, app_name)
        repo_name = f"sample-test-repo-{app_name.split('_')[-1]}"
        tag = "latest"
        # try:
        #     image_uri = build_and_push.build_image(
        #         folder=app_folder,
        #         repo_name=repo_name,
        #         aws_account_id=AWS_ACCOUNT_ID,
        #         region=REGION,
        #         tag=tag,
        #         fail_on="CRITICAL"
        #     )
        #     build_and_push.push_image(image_uri)
        #     print(f"✅ Done: {app_name} -> {image_uri}")
        # except Exception as exc:
        #     print(f"ERROR building/pushing {app_name}: {exc}")

if __name__ == "__main__":
    main()
