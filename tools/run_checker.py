"""Run Theo's verify_final_all_gates.py on Windows with a current Azure CLI, unchanged.

Adapts four things, without touching the checker's logic or results:
1. gcloud/az are .CMD files on Windows: call them by full path (shutil.which).
2. 'az ad device' no longer exists: ask Microsoft Graph for the same device list.
3. 'az ad user show' no longer returns userType/accountEnabled: ask Graph with $select.
4. 'az role assignment list' rejects --all together with --scope: drop --all.
"""
import runpy, shutil, subprocess, sys

GRAPH = "https://graph.microsoft.com/v1.0"
USER_FIELDS = "id,userPrincipalName,displayName,userType,accountEnabled,mail"
_original_run = subprocess.run


def _value_after(command, flag):
    return command[command.index(flag) + 1] if flag in command else None


def _adapt(command):
    if command[:4] == ["az", "ad", "device", "list"]:
        url = f"{GRAPH}/devices?$filter={_value_after(command, '--filter')}"
        return ["az", "rest", "--method", "get", "--url", url, "--query", "value", "--output", "json"]
    if command[:4] == ["az", "ad", "user", "show"]:
        url = f"{GRAPH}/users/{_value_after(command, '--id')}?$select={USER_FIELDS}"
        return ["az", "rest", "--method", "get", "--url", url, "--output", "json"]
    if command[:4] == ["az", "role", "assignment", "list"] and "--all" in command and "--scope" in command:
        return [part for part in command if part != "--all"]
    return command


def _run_adapted(command, *args, **kwargs):
    if isinstance(command, (list, tuple)) and command:
        command = _adapt(list(command))
        full_path = shutil.which(command[0])
        if full_path:
            command = [full_path, *command[1:]]
    return _original_run(command, *args, **kwargs)


subprocess.run = _run_adapted
checker = sys.argv[1]
sys.argv = sys.argv[1:]
runpy.run_path(checker, run_name="__main__")
