# Pseudocode for Harbor's trial lifecycle.

def run_trial(agent):
    image = build_task_image("environment/Dockerfile")
    workspace = start_container(image)

    if agent == "oracle":
        run_oracle(workspace, "solution/")
    else:
        run_agent(workspace, "instruction.md")

    submission = collect_artifacts(workspace, "/app/work", "/app/output")

    verifier = start_container(image)
    restore_artifacts(verifier, submission)
    upload_tests(verifier, "tests/", "/tests")
    return run_verifier(verifier)
