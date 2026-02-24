#!/usr/bin/env python3
import copy
import json
import os
import subprocess
import sys
import yaml

from pathlib import Path

DEFAULT_BRANCH = "main"

BASE_DIR = Path(__file__).parent

TEMPLATE_FILE = BASE_DIR.joinpath("config_template.yml")
GENERATED_FILE = BASE_DIR.joinpath("config_generated.yml")


def _force_all_systems():
    cmd = ['git', 'log', '--summary', 'HEAD^..HEAD', '--format=%s']
    res = subprocess.run(cmd, check=True, text=True, capture_output=True)
    out = res.stdout.strip()
    return '[force]' in out

def _changed_systems(files):
    with BASE_DIR.parent.joinpath("systems.json").open() as fp:
        valid = set(json.load(fp)["systems"].keys())

    if _force_all_systems():
        return list(valid)

    # add all systems to changed if templates changed
    systems_changed = []
    for file_path in files:
        if file_path.startswith("templates/"):
            print('INFO: templates changed, all systems will be deployed')
            systems_changed = valid
            break

    if not systems_changed:
        systems_changed = {
            file_path.split("/")[1]
            for file_path in files
            if file_path.startswith("systems/")
        }

    diff = systems_changed - valid
    if diff:
        print(
            f'WARNING: The following systems should be added to systems.json (since files under systems/ changed): {", ".join(diff)}'
        )

    return list(systems_changed)


def _changed_files():
    """
    Get changes files when running:
     - on feature branch
     - on default branch
     - tagged on default branch
    """
    cmd = ["git", "diff", "--name-only"]
    current_branch = os.getenv("CIRCLE_BRANCH")
    current_tag = os.getenv("CIRCLE_TAG")

    # Tag on default branch
    if current_tag and not current_branch:
        last_tag = subprocess.run(
            ["git", "describe", "--abbrev=0", "--tags", f"{current_tag}^"],
            check=True,
            text=True,
            capture_output=True,
        ).stdout.strip()
        cmd += [last_tag]
    elif current_branch == DEFAULT_BRANCH:
        # Compare with parent (avoiding dirty files)
        cmd += [f"{DEFAULT_BRANCH}^!"]
    else:
        # Compare with default branch
        cmd += [DEFAULT_BRANCH, current_branch]
    print(f"Detecting changed files with command `{' '.join(cmd)}`")
    res = subprocess.run(cmd, check=True, text=True, capture_output=True)
    return res.stdout.strip().splitlines()


def main():
    if not os.getenv("CIRCLE_TAG") and not os.getenv("CIRCLE_BRANCH"):
        print("Neither CIRCLE_BRANCH nor CIRCLE_TAG set, aborting...")
        sys.exit(1)

    changed_files = _changed_files()
    changed_systems = _changed_systems(changed_files)

    # Read template CI config
    with open(TEMPLATE_FILE) as fp:
        template_config = yaml.load(fp, Loader=yaml.FullLoader)

    # Update template with per system workflows
    if changed_systems:
        jobs = []
        prod_deploy_names = []
        create_release_job = None

        # Create per-system jobs for install, lint, test
        for job in template_config["workflows"]["build_test_hold_deploy"]["jobs"]:
            job_key = list(job.keys())[0]

            if job_key in ["install", "lint", "test"]:
                # Duplicate job per changed system
                for system in changed_systems:
                    system_job = copy.deepcopy(job)
                    job_name = f"{job_key}_{system}"

                    # Update job name and system_name parameter
                    system_job[job_key]["name"] = job_name
                    system_job[job_key]["system_name"] = system

                    # Update requires dependencies to point to per-system jobs
                    if "requires" in system_job[job_key]:
                        updated_requires = []
                        for req in system_job[job_key]["requires"]:
                            if req in ["install", "lint", "test"]:
                                updated_requires.append(f"{req}_{system}")
                            else:
                                updated_requires.append(req)
                        system_job[job_key]["requires"] = updated_requires

                    jobs.append(system_job)

            elif job_key == "create_release":
                create_release_job = job

        # Create per-system approval + deploy jobs
        for job in template_config["workflows"]["build_test_hold_deploy"]["jobs"]:
            job_key = list(job.keys())[0]

            if job_key == "deploy":
                for system in changed_systems:
                    deploy_job = copy.deepcopy(job)
                    deploy_name = f"{deploy_job['deploy']['name']}_{system}"

                    # Create manual approval job before deploy
                    approval_name = f"approve_{deploy_name}"
                    approval_job = {
                        approval_name: {
                            "type": "approval",
                            "requires": [f"lint_{system}", f"test_{system}"]
                        }
                    }

                    # Add filters from original deploy job
                    if "filters" in deploy_job["deploy"]:
                        approval_job[approval_name]["filters"] = deploy_job["deploy"]["filters"]

                    jobs.append(approval_job)

                    # Update deploy job to require approval
                    deploy_job["deploy"]["name"] = deploy_name
                    deploy_job["deploy"]["system_name"] = system

                    # Deploy requires its approval gate
                    deploy_job["deploy"]["requires"] = [approval_name]

                    jobs.append(deploy_job)

                    # Track production deploy jobs for release
                    if deploy_name.startswith("deploy_production"):
                        prod_deploy_names.append(deploy_name)

            elif job_key == "hold":
                # Remove the original hold job - we use per-system approvals now
                pass

        # Update create_release wf job with updated deploy names
        if create_release_job:
            create_release_job["create_release"]["requires"] = prod_deploy_names
            jobs.append(create_release_job)

        generated_config = {
            **template_config,
            **{"workflows": {"build_test_hold_deploy": {"jobs": jobs}}},
        }
    else:
        generated_config = template_config

    # Write generated CI config
    with open(GENERATED_FILE, "w+") as fp_out:
        yaml.dump(generated_config, fp_out, sort_keys=False)

    print("\n# Systems changed:")
    print("\n".join(changed_systems))
    print("\n# Changed files:")
    print("\n".join(changed_files))


if __name__ == "__main__":
    main()
