import pandas as pd
from typing import Dict, List
import os

from typing import Dict, List, Optional

class DockerfileConfig: 
    def __init__(
        self,
        base_image: str,
        workdir: str = "/app",
        copy: Optional[Dict[str, str]] = None,
        run_commands: Optional[List[str]] = None,
        env_vars: Optional[Dict[str, str]] = None,
        expose_ports: Optional[List[int]] = None,
        entrypoint: Optional[List[str]] = None,
        cmd: Optional[List[str]] = None
    ):
        self.base_image = base_image
        self.workdir = workdir
        self.copy = copy or {}
        self.run_commands = run_commands or []
        self.env_vars = env_vars or {}
        self.expose_ports = expose_ports or []
        self.entrypoint = entrypoint
        self.cmd = cmd

def generate_dockerfile(config: DockerfileConfig) -> str:
    lines = []

    # Required base + workdir
    lines.append(f"FROM {config.base_image}")
    if config.workdir:
        lines.append(f"WORKDIR {config.workdir}")

    # COPY
    for src, dest in config.copy.items():
        lines.append(f"COPY {src} {dest}")

    # RUN
    for cmd in config.run_commands:
        lines.append(f"RUN {cmd}")

    # ENV
    for key, value in config.env_vars.items():
        lines.append(f"ENV {key}={value}")

    # EXPOSE
    for port in config.expose_ports:
        lines.append(f"EXPOSE {port}")

    # ENTRYPOINT & CMD
    if config.entrypoint:
        lines.append(f'ENTRYPOINT {config.entrypoint}')
    if config.cmd:
        lines.append(f'CMD {config.cmd}')

    return "\n".join(lines)

def load_configs_from_excel(file_path: str) -> List[DockerfileConfig]:
    df = pd.read_excel(file_path)
    configs = []

    for _, row in df.iterrows():
        # COPY pairs
        copy = {}
        if not pd.isna(row.get("copy_pairs", "")):
            for pair in str(row["copy_pairs"]).split(";"):
                if ":" in pair:
                    src, dest = pair.split(":", 1)
                    copy[src.strip()] = dest.strip()

        # RUN commands
        run_commands = []
        if not pd.isna(row.get("run_commands", "")):
            run_commands = [cmd.strip() for cmd in str(row["run_commands"]).split(";") if cmd.strip()]

        # ENV vars
        env_vars: Dict[str, str] = {}
        if not pd.isna(row.get("env_vars", "")):
            for kv in str(row["env_vars"]).split(";"):
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    env_vars[k.strip()] = v.strip()

        # Ports
        expose_ports: List[int] = []
        if not pd.isna(row.get("expose_ports", "")):
            expose_ports = [int(p.strip()) for p in str(row["expose_ports"]).split(";") if p.strip()]

        # Entrypoint & Cmd
        entrypoint = str(row["entrypoint"]).split() if not pd.isna(row.get("entrypoint")) else None
        cmd = str(row["cmd"]).split() if not pd.isna(row.get("cmd")) else None

        configs.append(
            DockerfileConfig(
                base_image=str(row["base_image"]),
                workdir=row.get("workdir", "/app"),
                copy=copy,
                run_commands=run_commands,
                env_vars=env_vars,
                expose_ports=expose_ports,
                entrypoint=entrypoint,
                cmd=cmd
            )
        )

    return configs


def create_dockerfiles_for_all_apps(excel_path: str, output_dir: str) -> None:
    configs = load_configs_from_excel(excel_path)
    for i, config in enumerate(configs, start=1):
        app_name = f"app_{i}"
        dockerfile_content = generate_dockerfile(config)
        folder = os.path.join(output_dir, app_name)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "Dockerfile"), "w") as f:
            f.write(dockerfile_content)
        print(f"✅ Dockerfile generated for {app_name} at {folder}/Dockerfile")

