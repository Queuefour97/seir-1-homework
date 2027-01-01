# SEIR-1 Cross-Cloud IAM Lab (Class 7.5), Jorune Simpkins

A Windows Server 2025 VM in **Google Cloud** is managed through **Azure Arc**, joined to **Microsoft Entra ID**, and logged into by an Entra user (**hansolo@petchocolate.com**, with MFA). Access is controlled only by the Azure RBAC role **Virtual Machine User Login**.

**Homework (Dec 26):** create a resource in GCP (Gate 1) → add it to Entra ID (Gates 2–3) → give a user access (Gates 4–5). Gates 6–7 finish the lab.

**Final checker:** `AUTOMATED FINAL-STATE VERIFICATION PASSED`, 49 PASS / 0 FAIL / 0 ERROR / 5 MANUAL ([output](checker_final_output.txt), [report](final_all_gates_report.json)). The 5 MANUAL checks are covered by the screenshots below.

## Environment

| Item | Value |
|---|---|
| GCP project / zone | class75-jorunesimpkins-490100 / us-central1-a |
| VM | seir-crosscloud-01, e2-standard-2, windows-2025 image family |
| RDP rule | seir-allow-rdp, TCP 3389 from my IP /32 only, tag seir-rdp |
| Azure | Azure subscription 1, resource group SEIR-ARC-RG (eastus) |
| Entra tenant | petchocolate.com (Entra ID P1, Conditional Access MFA for all users) |
| User / group | hansolo@petchocolate.com (Member), SEIR_ARC_Users (security group) |

## Evidence

| Gate | What it proves | Screenshots |
|---|---|---|
| 1 GCP VM | VM running, RDP restricted to my IP, Windows Server 2025, local login works, metadata reachable | gate1_vm_create, gate1_firewall, gate1_rdp_test, gate1_server_manager, gate1_inside_vm, gate1_metadata |
| 2 Azure Arc | Providers registered, agent installed and **Connected**, SystemAssigned identity, Cloud Provider GCP | gate2_azure_rg, gate2_providers, gate2_agent_install, gate2_azcmagent_check, gate2_connected, gate2_azcmagent_show, gate2_azure_side |
| 3 Entra device | AADLoginForWindows **Succeeded**, `dsregcmd` AzureAdJoined **YES**, same Device ID in Entra | gate3_extension_succeeded, gate3_dsregcmd, gate3_entra_device, gate3_extra |
| 4 Entra user | hansolo is Member, enabled, on the custom domain | gate4_entra_user |
| 5 Direct access | Role assigned to the user → Entra + MFA RDP login as `azuread\hansolo`; not a local admin | gate5_role_assigned, gate5_hansolo_login, gate5_not_admin |
| 6 Group access | Role moved to SEIR_ARC_Users: in → allowed, out → denied after MFA, back in → allowed | gate6_group_role, gate6_group_login, gate6_removed, gate6_denied, gate6_restored, gate6_restored_login |
| 7 Revocation | Group role removed; VM, Arc, extension, user and membership unchanged; fresh login denied | gate7_revoked, gate7_extension_still_ok, gate7_denied |

## Key idea

- **Identity:** who Han Solo is (Entra user).
- **Authentication:** proving it (password + Microsoft Authenticator MFA).
- **Authorization:** what he may do (RBAC role on the Arc machine).

Gate 7 shows the difference: the same user, same password and same MFA succeed at authentication, but with the role removed the VM refuses the login.

See [troubleshooting.md](troubleshooting.md) for the problems I hit and how I fixed them. `tools/run_checker.py` is a small wrapper that lets Theo's checker run unchanged on Windows with Azure CLI 2.94 (explained in troubleshooting #6).
