# Troubleshooting evidence: SEIR-1 Cross-Cloud IAM Lab

Each entry: symptom → suspected layer → commands → relevant output → diagnosis → remediation → verification.

## 1. Local admin RDP login failed (Gate 1)
- **Symptom:** "Your credentials did not work" when logging in as seir-local-admin.
- **Suspected layer:** authentication (account name), not network.
- **Commands:** `Test-NetConnection <VM IP> -Port 3389`
- **Relevant output:** `TcpTestSucceeded : True`; the dialog showed `SIMPKIJ3421\seir-local-admin`.
- **Diagnosis:** Windows used my **own PC** as the account's domain, so it looked for the user on my laptop.
- **Remediation:** sign in as `seir-crosscloud-01\seir-local-admin`.
- **Verification:** RDP session opened; `hostname` = seir-crosscloud-01 (gate1_inside_vm).

## 2. RDP timed out after restarting the VM (Gate 2)
- **Symptom:** "The two computers couldn't connect in the amount of time allotted."
- **Suspected layer:** network (VM state, external IP, firewall).
- **Commands:** `gcloud compute instances list`, `curl -4 ifconfig.me`, `gcloud compute firewall-rules describe seir-allow-rdp`, `Test-NetConnection <IP> -Port 3389`
- **Relevant output:** RUNNING, new IP, firewall still matched my /32, then TcpTestSucceeded True.
- **Diagnosis:** Windows was still finishing startup; also, a stopped VM gets a **new ephemeral IP** (the old IP may now belong to someone else).
- **Remediation:** retried against the new IP; updated the hosts-file entry for seir-crosscloud-01 after each restart.
- **Verification:** RDP connected.

## 3. `azcmagent check` / `azcmagent connect` failed (Gate 2)
- **Symptom:** `FATAL The --location flag must be set`; then `failed to get token: DeviceCodeCredential: context deadline exceeded`; later `401` and `'azcmagent' is not recognized`.
- **Suspected layer:** agent tooling and Azure authentication.
- **Diagnosis:** (a) agent 1.71 needs `--location` for `check`; (b) the browser sign-in timed out while Edge first-run and a passkey registration prompt were in the way, and the tenant blocks the device-code fallback; (c) the token route failed because the clipboard was overwritten (the token variable held command text → 401); (d) the PowerShell window was opened before the install, so PATH didn't include azcmagent.
- **Remediation:** `azcmagent check --location eastus`; finished Edge setup, skipped the passkey prompt, reran `azcmagent connect` in a **new** admin PowerShell and completed the browser sign-in quickly.
- **Verification:** `Connected machine to Azure`; `azcmagent show` → Agent Status Connected (gate2_connected, gate2_azcmagent_show).

## 4. Role assignment failed with MissingSubscription (Gate 5)
- **Symptom:** `(MissingSubscription) The request did not have a subscription or a valid tenant level resource provider.`
- **Suspected layer:** client (command arguments), because both IDs printed correctly.
- **Diagnosis:** Git Bash (MSYS) rewrote the scope `/subscriptions/...` into a Windows file path.
- **Remediation:** `export MSYS_NO_PATHCONV=1` for the `az role` commands, then `unset MSYS_NO_PATHCONV` (leaving it on broke the gcloud launcher).
- **Verification:** role list shows hansolo → Virtual Machine User Login (gate5_role_assigned).

## 5. "Password incorrect" during the denial test (Gate 6)
- **Symptom:** sign-in kept returning to the password screen.
- **Suspected layer:** authentication vs authorization; needed to tell them apart.
- **Commands:** Entra sign-in log via Graph: `az rest --method get --url "https://graph.microsoft.com/v1.0/auditLogs/signIns?$filter=userPrincipalName eq 'hansolo@petchocolate.com'&$top=6"`
- **Relevant output:** error **50126** (invalid username or password) before the reset; no lockout (no 50053). Also an earlier **50206** (first-time consent for remote desktop to the device).
- **Diagnosis:** the early attempts used the wrong password. That is an **authentication** failure and not valid evidence for an authorization denial.
- **Remediation:** reset the password with `az ad user update --password ... --force-change-password-next-sign-in false`, then retried.
- **Verification:** password + MFA approved, then returned to the prompt: authorization denied because he was no longer in the group (gate6_denied). Re-adding him restored access (gate6_restored_login).

## 6. Final checker reported FAILED although the lab was correct
- **Symptom:** first run: `Command not found: gcloud` / `az` even though both were detected as installed. Second run: `'device' is misspelled`, User type `None`, `accountEnabled not returned`, `group or scope are not required when --all is used`.
- **Suspected layer:** the checker's environment (Windows + Azure CLI version), not the lab.
- **Diagnosis:** (a) on Windows gcloud/az are `.CMD` files, and Python `subprocess` can't start them by bare name; (b) Azure CLI 2.94 removed `az ad device`, `az ad user show` no longer returns userType/accountEnabled, and `role assignment list` rejects `--all` with `--scope`.
- **Remediation:** `tools/run_checker.py` runs Theo's checker **unchanged** but passes the full path to each tool and asks Microsoft Graph for the same device and user fields (dropping `--all` when `--scope` is given). The checker's logic and pass/fail rules are untouched.
- **Verification:** `AUTOMATED FINAL-STATE VERIFICATION PASSED`, 49 PASS / 0 FAIL / 0 ERROR (checker_final_output.txt, final_all_gates_report.json). Independently, the same values were confirmed earlier with my own commands (gate3_entra_device, gate4_entra_user).
