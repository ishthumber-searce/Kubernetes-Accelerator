import os
import base64
import subprocess
from typing import Optional, Dict, List, Tuple
import boto3

class BuildPushError(Exception):
    pass

def _ensure_ecr_repo(repo_name: str, region: str) -> None:
    ecr = boto3.client("ecr", region_name=region)
    try:
        ecr.create_repository(repositoryName=repo_name)
        print(f"✅ Created ECR repo: {repo_name}")
    except ecr.exceptions.RepositoryAlreadyExistsException:
        print(f"ℹ️ ECR repo already exists: {repo_name}")

def _ecr_login(region: str) -> str:
    """
    Log the local docker client into ECR using boto3 auth token.
    Returns the ECR registry endpoint used (e.g. 12345.dkr.ecr.ap-south-1.amazonaws.com)
    """
    ecr = boto3.client("ecr", region_name=region)
    auth_data = ecr.get_authorization_token()["authorizationData"][0]
    auth_token = auth_data["authorizationToken"]  # base64 of "user:password"
    proxy_endpoint = auth_data["proxyEndpoint"]  # e.g. https://<account>.dkr.ecr.<region>.amazonaws.com

    decoded = base64.b64decode(auth_token).decode()
    if ":" not in decoded:
        raise BuildPushError("Unexpected ECR auth token format")
    username, password = decoded.split(":", 1)

    # docker login requires endpoint without protocol for some clients; use proxy_endpoint as-is
    print(f"🔑 Logging into ECR: {proxy_endpoint}")
    p = subprocess.run(
        ["docker", "login", "--username", username, "--password-stdin", proxy_endpoint],
        input=password.encode(),
        check=False,
        capture_output=True,
    )
    if p.returncode != 0:
        raise BuildPushError(f"docker login failed: {p.stderr.decode().strip()}")
    print("✅ Docker login successful")
    # normalize endpoint to host-only (strip https://)
    return proxy_endpoint.replace("https://", "")



def build_image(
    folder: str,
    repo_name: str,
    aws_account_id: str,
    region: str,
    tag: str = "latest",
    dockerfile: str = "Dockerfile",
    build_args: Optional[Dict[str, str]] = None,
    no_cache: bool = False,
    buildx: bool = False,
    platforms: Optional[List[str]] = None,
    fail_on: str = "CRITICAL"
) -> str:
    """
    Build the Dockerfile located in `folder` and tag it for ECR.
    Returns image_uri.
    """
    dockerfile_path = os.path.join(folder, dockerfile)
    if not os.path.isfile(dockerfile_path):
        raise BuildPushError(f"Dockerfile not found at {dockerfile_path}")
    _ensure_ecr_repo(repo_name, region)
    registry = _ecr_login(region)
    image_uri = f"{aws_account_id}.dkr.ecr.{region}.amazonaws.com/{repo_name}:{tag}"

    if buildx:
        if not platforms:
            raise BuildPushError("buildx=True requires 'platforms' to be provided (e.g. ['linux/amd64'])")
        platform_arg = ",".join(platforms)
        cmd = [
            "docker", "buildx", "build",
            "--platform", platform_arg,
            "-t", image_uri,
            "-f", dockerfile_path,
            folder,
        ]
        # add build args
        if build_args:
            for k, v in build_args.items():
                cmd.extend(["--build-arg", f"{k}={v}"])
        if no_cache:
            cmd.insert(2, "--no-cache")
        print("🔨 Running buildx:", " ".join(cmd))
        p = subprocess.run(cmd, check=False, capture_output=True, text=True)
        if p.returncode != 0:
            raise BuildPushError(f"buildx build failed:\n{p.stderr}")
        print("✅ buildx build completed")
    else:
        build_cmd = ["docker", "build"]
        if no_cache:
            build_cmd.append("--no-cache")
        if build_args:
            for k, v in build_args.items():
                build_cmd += ["--build-arg", f"{k}={v}"]
        build_cmd += ["-t", image_uri, "-f", dockerfile_path, folder]
        print("🔨 Running docker build:", " ".join(build_cmd))
        p = subprocess.run(build_cmd, check=False, capture_output=True, text=True)
        if p.returncode != 0:
            raise BuildPushError(f"docker build failed:\n{p.stderr}")
        print("✅ docker build completed")

        print("🔎 Scanning image with Trivy...")
        scan_cmd = ["trivy", "image", "--severity", fail_on, "--exit-code", "1", f"{image_uri}"]
        result = subprocess.run(scan_cmd)
        if result.returncode != 0:
            print(f"❌ Vulnerabilities of severity {fail_on} found. Aborting push.")
            raise BuildPushError(f"Vulnerabilities of severity {fail_on} found. Aborting push.")
        
    return image_uri

def push_image(image_uri: str) -> None:
    print(f"🐳 Pushing image: {image_uri}")
    p = subprocess.run(["docker", "push", image_uri], check=False, capture_output=True, text=True)
    if p.returncode != 0:
        raise BuildPushError(f"docker push failed:\n{p.stderr}")
    print(f"✅ Image pushed: {image_uri}")
