# TODO — engineering work queue

The authoritative engineering backlog for this repository. Every actionable engineering item
discovered anywhere in the repository lives here, ordered by phase and dependency so an engineer
can pick up work without rediscovering the findings.

Items requiring external input — an approval, an account, a credential, an access grant — belong
in [`REVIEW.md`](REVIEW.md), not here. Completed work is recorded in [`CHANGELOG.md`](CHANGELOG.md).

**Last reviewed:** 2026-12-20 (the owner's decisions of that day close or settle T-404, T-505, T-721, T-722, T-723,
T-724, T-728, T-738 (1), T-739 and T-746, and add T-748; and, earlier that day, a pass over the Phase 7 rows and T-402: T-402, T-705, T-711, T-713, T-717, T-721, T-728,
T-735, T-737, T-740 and T-747 were re-read against the code, the AddOn and the GitHub runs each one names). The last full pass
of every row was 2026-09-23. Rows checked between those dates: T-728 on 2026-10-24; T-730 on 2026-12-31; T-721, T-722, T-724, T-726 (bounds
only), T-728 and T-729 on 2026-10-25, where each `[VERIFY]` marker was resolved against vendor documentation or given a
recorded reason to stay.

| Phase | Theme | Items |
|---|---|---|
| [Phase 1](#phase-1--critical-fixes) | Critical fixes — repository states something untrue | T-101 – T-104 |
| [Phase 2](#phase-2--security-improvements) | Security improvements | T-201 – T-204 |
| [Phase 3](#phase-3--deployment-readiness) | Deployment readiness | T-301 – T-305 |
| [Phase 4](#phase-4--technical-debt) | Technical debt | T-401 – T-419 |
| [Phase 5](#phase-5--feature-enhancements) | Feature enhancements + appliance migration | T-501 – T-509 |
| [Phase 6](#phase-6--documentation-improvements) | Documentation improvements | T-601 – T-608 |
| [Phase 7](#phase-7--version-10-follow-ups) | Version 1.0 follow-ups — open rows of the v1.0 findings register | T-701 – T-750 |

---

## Phase 1 — Critical fixes

Work in this phase corrects places where the repository asserts something that is no longer true.
Each one actively misleads an engineer or a workflow run.

### T-101 — Workflow 212 fail-fast guard contradicts the AWS Terraform it guards

- **Priority:** High
- **Description:** `.github/workflows/212-deploy-aws-split.yml` fails every job with
  `"infra/terraform/providers/aws/* has no resources yet"`. That is no longer accurate: the eight
  AWS provider modules declare 90 resources between them (ai 3, compute 25, database 2,
  identity 16, observability 22, runtime 10, security 4, storage 8). The guard is correct that the
  stack must not be applied yet, but its stated reason is wrong — the real blocker is human
  account setup, not missing code.
- **Dependencies:** None to correct the message. Removing the guard entirely depends on
  `REVIEW.md` → R-001, R-002, R-003.
- **Recommended action:** Rewrite the three `::error::` messages to name the actual blocker
  (AWS account, state backend, and OIDC deploy role — `REVIEW.md` R-001/R-002/R-003) and to point
  at `REVIEW.md` rather than only at issue #110. Keep the fail-fast behaviour until those
  blockers clear.
- **Status:** Done — the header comment and all three `::error::` messages in
  `212-deploy-aws-split.yml` were rewritten to name the real blocker. They now state that the eight
  provider modules declare 90 resources (so this is not a missing-code problem), point at
  `REVIEW.md` R-001 (AWS account), R-002 (S3 state backend + DynamoDB lock table), and R-003 (OIDC
  deploy role in CI secrets) as the human-owned prerequisites, and cross-reference `TODO.md` T-501
  for the real implementation, keeping the issue #110 link as background rather than the sole
  pointer. Fail-fast behaviour and the three-job `policy-gates → plan → apply` shape are unchanged;
  each job still `exit 1`s. The `plan` and `apply` messages are now job-specific — naming the
  missing backend and the missing reviewed plan respectively — rather than three copies of one
  string. Recorded in [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** The guard jobs mirror `211-deploy-azure-split.yml`'s input
  contract and job shape on purpose — preserve that shape when the guard is replaced with real
  steps (see T-501), so the two clouds keep a single deploy interface.

### T-102 — `.env.example` points at a workflow number that does not exist

- **Priority:** Medium
- **Description:** `.env.example` line 6 says *"Workflow 110-sync-keys.yml can download a
  populated .env from Azure Key Vault as a 1-day artifact."* There is no `110-*` workflow; the
  Key Vault sync workflow is `340-sync-keys.yml`. An engineer following the hint finds nothing.
- **Dependencies:** None.
- **Recommended action:** Correct the reference to `340-sync-keys.yml`. While in the file, verify
  the other two workflow references it makes against `.github/workflows/`.
- **Status:** Done — `.env.example` lines 6 and 35 corrected (`110-sync-keys.yml` →
  `340-sync-keys.yml`; the variables comment now names the real consumers 000, 100, 211, 220,
  330–360). The suggested grep across `scripts/` and `.github/` found two further stale names in
  `scripts/Initialize-CnaGitHubSecrets.ps1` (`210-deploy-azure.yml` → `211-deploy-azure-split.yml`,
  `110-sync-keys.yml` → `340-sync-keys.yml`); both corrected. `.env.example` line 164's reference
  to workflow 320 was verified as valid. Recorded in [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** The workflow numbering was rebanded at some point (the 000/100/
  200/300 bands). Other stale numeric references may exist in scripts — grep for `\b0[0-9]{2}-`
  and `\b1[0-9]{2}-` across `scripts/` and `.github/` when fixing this.

### T-103 — Verify the ADR pages referenced by the changelog exist in the Wiki (withdrawn 2026-10-27)

- **Priority:** None
- **Description:** Withdrawn: the GitHub Wiki was deleted on 2026-10-27 (`REVIEW.md` R-031), so there are no wiki pages
  left to confirm. Long-form documentation now goes in the `docs/` folder, and which of the old wiki pages come back
  there is the owner's choice (`REVIEW.md` R-032). `CHANGELOG.md` entries that say the ADRs were added to the wiki are dated records and
  stay as written. If the owner brings the ADRs back, the five subjects (Anthropic removal, smoke-test removal, Entra
  redirect-URI ownership, Key Vault network hardening target, container image-pull strategy) are described in
  `CHANGELOG.md` under `[Unreleased]` → Added/Removed, so a page can be rebuilt from there.
- **Status:** Withdrawn — 2026-10-27.

### T-104 — Add a `Microsoft.AlertsManagement` registration check to workflow 100

- **Priority:** Medium
- **Description:** Azure apply fails partway through if the subscription has not registered the
  `Microsoft.AlertsManagement` provider, and the failure surfaces roughly 20 minutes into a
  `211-deploy-azure-split.yml` run. Workflow `100-validate-prereqs.yml` validates secrets,
  variables, and OIDC but not resource-provider registration.
- **Dependencies:** `REVIEW.md` → R-007 (now closed — see Status).
- **Recommended action:** Add a registration-state assertion to `100-validate-prereqs.yml`,
  failing with a message that names the provider and points at `REVIEW.md` → R-007.
- **Status:** Done, but not as written — **the premise was stale, and the note below turned out to
  be the whole item.**
  1. **`Microsoft.AlertsManagement` is not needed and has not been for some time.** The split
     refactor removed alerting from the Azure roots: `infra/` contains no
     `azurerm_application_insights`, no `azurerm_monitor_smart_detector_alert_rule`, no
     `azurerm_monitor_metric_alert`, and no `azurerm_monitor_action_group`. The only monitor
     resource left is `azurerm_monitor_diagnostic_setting` (`Microsoft.Insights`). Both
     `azapi_resource` declarations resolve to namespaces already covered
     (`Microsoft.CognitiveServices/accounts/projects`,
     `Microsoft.Network/networkWatchers/flowLogs`). `REVIEW.md` → R-007 is closed on this basis —
     it was asking the subscription owner for something no longer required.
  2. **A provider check already existed** in `100-validate-prereqs.yml`, and already carried a
     comment saying AlertsManagement had been dropped. So the item as written was asking for a
     check that was there.
  3. **The real gap was coverage.** That check asserted `Microsoft.App` and `Microsoft.Insights`
     only — 2 of the 10 namespaces these roots actually need. `Microsoft.Cdn`,
     `Microsoft.CognitiveServices`, and `Microsoft.DBforPostgreSQL` in particular are commonly
     *not* registered by default on a fresh subscription, and each fails partway through apply
     exactly as R-007 described. The list is now derived from the declared resource types and
     covers all ten, declared once as `REQUIRED_PROVIDERS` with each namespace commented with the
     resources that require it.
  `Microsoft.Resources` and `Microsoft.Authorization` are deliberately excluded — they are
  registered on every subscription and cannot be unregistered, so asserting them is noise. The
  loop also distinguishes `Registering` (transient; wait and re-run) from `NotRegistered` (run
  `az provider register`), because telling someone to re-register a provider that is mid-flight is
  wrong advice. It reports every failing provider before exiting rather than stopping at the
  first. Verified with a stubbed `az` covering all three states.
- **Notes for future engineers:** Check whether any other provider registration is assumed by the
  Azure roots while adding this — the same class of late failure applies to every one of them.
  This note was the actual work. Keep `REQUIRED_PROVIDERS` in sync when adding a service; the
  workflow comment carries the `grep` that regenerates the resource-type list.

---

## Phase 2 — Security improvements

### T-201 — Consume the `github_deploy_role_arn` output in CI

- **Priority:** High
- **Description:** The `identity` module outputs `github_deploy_role_arn` for the role CI assumes
  via `AssumeRoleWithWebIdentity`. Nothing reads that output — CI trigger wiring was explicitly
  out of scope of the AWS code-generation work.
- **Dependencies:** `REVIEW.md` → R-003 (the role must exist and its ARN must be stored as a
  repository secret).
- **Recommended action:** Reference the stored secret from `212-deploy-aws-split.yml` using
  `aws-actions/configure-aws-credentials` with `id-token: write`, matching the OIDC-only
  credential policy used on the Azure side. No long-lived AWS keys.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.
- **Notes for future engineers:** The deploy role's trust `sub` condition is scoped to
  `repo:<owner>/<repo>:*`. If the workflow is ever moved to a reusable workflow in another
  repository, that condition must be widened deliberately — it is the only thing preventing
  another repository from assuming the role.

### T-202 — Remove placeholder defaults from the identity module's GitHub variables

- **Priority:** Medium
- **Description:** `github_owner` and `github_repository` default to
  `<GITHUB_OWNER_PLACEHOLDER>` and `<GITHUB_REPO_PLACEHOLDER>` in
  `infra/terraform/providers/aws/identity/variables.tf` and
  `infra/terraform/environments/aws/{dev,prod}/workload/variables.tf`. These are the only literal
  placeholder strings committed anywhere in the AWS Terraform. A default that is syntactically
  valid but semantically wrong will apply successfully and produce a deploy role no one can
  assume.
- **Dependencies:** None.
- **Recommended action:** Drop the defaults so Terraform requires the values, or add a
  `validation` block rejecting any value containing `PLACEHOLDER`.
- **Status:** Done — all six placeholder defaults removed, making the variables required:
  `github_owner` and `github_repository` in
  `infra/terraform/providers/aws/identity/variables.tf` and in both
  `infra/terraform/environments/aws/{dev,prod}/workload/variables.tf`. No literal `PLACEHOLDER`
  string remains anywhere under `infra/`. The "make it required" option was chosen over a
  `validation` block because it is the stricter of the two — a validation rejecting `PLACEHOLDER`
  still permits an empty or wrong value, whereas an absent default makes Terraform refuse to plan.
  Verified safe: nothing supplied these from a default. The drift workflows (350/360) target the
  *Azure* roots, and the only workflow touching the AWS roots is 212, whose three jobs all fail
  fast before Terraform runs. `211-deploy-azure-split.yml` and both drift workflows already pass
  `-var="github_owner=..."` and `-var="github_repository=..."` explicitly — that is the pattern the
  AWS deploy path should follow when T-501 implements it. Recorded in
  [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** Everything else a human must supply is *not* a token in the
  source — account ID, partition, and region resolve from `data.aws_caller_identity.current`,
  `data.aws_partition.current`, and `var.aws_region`; backend settings arrive at
  `terraform init` via `-backend-config`; secrets arrive as `sensitive` variables at apply. Do not
  add new placeholder-string defaults; make the variable required instead.

### T-203 — Confirm no legacy OIDC thumbprint is reused

- **Priority:** Medium
- **Description:** The current `identity` module intentionally omits `thumbprint_list` on
  `aws_iam_openid_connect_provider.github` — AWS provider v5 validates GitHub's OIDC endpoint
  against its trusted CA store, so the legacy thumbprint is no longer required. The superseded
  `migrate/iam.tf` root contains an old placeholder thumbprint that must not be copied forward.
- **Dependencies:** Overlaps with T-401 (retiring `migrate/`).
- **Recommended action:** Verify no thumbprint appears in `infra/terraform/providers/aws/identity/`
  and add a short comment recording why it is absent, so a future reviewer does not "fix" the
  omission.
- **Status:** Done — verified and documented in code. `grep -rn thumbprint infra/` returns **only
  comment lines**: there is no `thumbprint_list` value anywhere under `infra/`, so nothing was
  copied forward. The legacy placeholder existed only in the superseded root, at
  `migrate/iam.tf:139` and `migrate/scripts/Initialize-Migration.ps1:97` — forty `f`s, never a real
  thumbprint — and is now gone from the tree with T-401 (recoverable from history at `7a6b1fa`).
  A short comment already existed above `aws_iam_openid_connect_provider.github`; it was expanded
  rather than duplicated, and now records three things a future reviewer needs: *why* the omission
  is correct (provider 5.x validates GitHub's endpoint against its own trusted CA store), that the
  `migrate/` placeholder must not be copied in, and — the part previously recorded only here in
  `TODO.md` — the one-provider-per-account constraint, with the concrete `terraform import` command
  to use when the target account already has one. That last point is the difference between a clean
  first apply and a failed one, so it belongs next to the resource rather than in the backlog.
  `terraform fmt -check -recursive` still passes and the file's LF endings are unchanged.
- **Notes for future engineers:** AWS permits exactly one GitHub OIDC provider per account. If the
  target account already has one, the module must import it rather than create it — a duplicate
  create fails the whole apply. This is now also stated in the module itself, which is where it will
  actually be read; keep the two in step if either changes.

### T-204 — Triage the 8 open Dependabot advisories on the default branch

- **Priority:** High
- **Category:** Security / dependencies
- **Description:** Pushing a branch during the 2026-08-17 review returned a GitHub advisory notice:
  *"GitHub found 8 vulnerabilities on the original repository's default branch
  (7 high, 1 moderate)."* Nothing in `TODO.md` or `REVIEW.md` tracks dependency vulnerabilities, so
  these are currently unowned. The individual advisories were not readable from the review
  environment (no Dependabot access), so the affected packages and ecosystems are unconfirmed —
  the repository ships both a Python dependency set (`pyproject.toml`) and a Node one
  (`apps/network-assessment-web/package.json`).
- **Dependencies:** None.
- **Recommended action:** Open
  [this repository's Dependabot alerts page](https://github.com/saulpatinojr/HCW-NetworkEyes_App/security/dependabot)
  (the original repository's page is gone with that repository — `REVIEW.md` → R-014),
  triage each of the 8 alerts, and record the outcome here — patch, pin, or an explicit accepted-risk
  note with a reason. Prioritise anything reachable from the web platform's request path. Check
  whether `.github/dependabot.yml` covers both ecosystems (`pip` and `npm`) and both lockfiles; if
  an ecosystem is unwatched, alerts for it will never be raised in the first place.
- **Status:** Done — remediated in the `apps/network-assessment-web` npm tree; `npm audit` goes from 4 vulnerable
  packages (3 high, 1 moderate) to **0**, and `pip-audit` over `pyproject.toml` reports no known
  vulnerabilities, confirming the advisories were entirely Node-side as the notes below predicted.
  Fixes: `next` 16.2.11 → 16.3.1 and `eslint-config-next` to match (postcss path traversal,
  GHSA-6g55-p6wh-862q and its incomplete-fix follow-up); `postcss` floor raised to `^8.5.23`
  (resolves 8.5.26); `nanoid` 3.3.12 → 3.3.18 (infinite loop on zero/negative size);
  `brace-expansion` 1.1.16 → 1.1.18 and 5.0.7 → 5.0.9 (unbounded-expansion DoS, CVE-2026-14257 and
  its mitigation bypass). The two transitive packages are pinned through targeted `overrides`
  entries in `package.json` rather than a blanket tree refresh, per the standard of preferring
  pinned versions in security-sensitive dependencies. `.github/dependabot.yml` was checked as the
  recommended action asked: it already covers `pip`, `npm` (at `/apps/network-assessment-web`), `github-actions`,
  and `docker`, so no ecosystem is unwatched. Verified with `npm ci --legacy-peer-deps`,
  `tsc --noEmit`, and a full `next build` (all routes compile). Recorded in
  [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Follow-up (same day):** Dependabot alert #30 — *"DeepmergeTS has stack exhaustion when merging
  recursive object graphs"*, GHSA-ggr8-5vv4-36mx / CVE-2026-40345, high, CVSS 4.0 8.2 — was raised
  after the work above and is now also fixed. It is the concrete instance of the caveat below:
  `npm audit` reported **0** while this advisory was live, because it was published the same day and
  the npm registry's advisory database had not yet picked it up. GitHub's advisory database is ahead
  of `npm audit`; treat a clean `npm audit` as necessary but not sufficient.
  `deepmerge-ts` reaches the tree only through `prisma` → `@prisma/config@6.19.3`, which pins it at
  **exactly** `7.1.5`, and the Prisma 6.20 prerelease still pins 7.1.5 — so no Prisma release
  resolves this and an `overrides` entry is the only route. Fixed to `^8.0.1` (patched in 8.0.0).
  Forcing a new major onto a dependency Prisma pins exactly is the risk here, so it was verified
  rather than assumed: both versions are ESM with identical `engines` (node >=16); `prisma generate`,
  `prisma version`, `prisma migrate deploy --help`, and `prisma validate` (with `DATABASE_URL` set)
  all succeed; `next build` is clean; and the advisory's own case — two objects self-referencing
  through identical property paths — merges without stack exhaustion on 8.0.1 while ordinary merges
  are unchanged.
- **Docker ecosystem (same-day follow-up):** both pinned base image digests were found stale against
  their tags and refreshed — `node:24-alpine` `a0b9bf06…` → `d32cdf61…` and `python:3.14-slim`
  `cea0e604…` → `ce407646…`, ten `FROM` lines across four Dockerfiles. This is the ecosystem neither
  `npm audit` nor `pip-audit` sees, so it was checked by resolving each tag's current digest from the
  registry and comparing. Note what that does and does not prove: a stale digest means the pin is
  behind, **not** that it carried a CVE — confirming that needs an image scan. The bump could not be
  build-verified locally (no Docker daemon in the review environment) and relies on CI's Docker build
  smoke test plus the existing `docker/scout-action` step. Image internals could not be inspected
  either: the registry's manifest endpoints are reachable through the agent proxy but blob fetches
  redirect to a CDN host it blocks, so the Node/Python patch levels inside the new images were not
  compared against the old ones.
- **GitHub Actions ecosystem: still unverified.** 14 distinct actions are SHA-pinned across the
  workflows. Whether those SHAs are current cannot be checked from an environment whose GitHub access
  is scoped to this repository, since it requires reading the action repositories. Treat this
  ecosystem as an open question, not as clean — it and Docker are the two places a Dependabot alert
  can hide from both auditors.
- **Notes for future engineers:** The alert *count* was never fully reconciled — the Dependabot REST
  API returns 403 for the automation token, so the alerts could not be enumerated and mapped
  one-to-one onto the advisories fixed here; alert #30 surfaced only because a human read the alerts
  page. Confirm that page is clear before closing this out; anything remaining is something
  `npm audit` and `pip-audit` do not see (a GitHub Actions or Docker base-image advisory, both of
  which Dependabot also watches).
  Two traps when regenerating this lockfile: (1) it is stored with **LF** endings while
  `package.json` is **CRLF**, and npm rewrites the lockfile as CRLF on this platform — convert back
  or the diff becomes the whole file; (2) regenerate with **npm 11+**, matching the web image's Node 24 (`node:24-trixie-slim` since
  2026-11-07; `node:24-alpine` before), because npm 10 silently strips the `libc` fields that select the musl vs glibc native
  binaries for `@next/swc` and `@tailwindcss/oxide` (restored 2026-11-08, T-742: a plain `--package-lock-only` run keeps
  existing entries as they are, so remove the entries that carry `os`/`cpu` first and let npm 11 fetch them again). Also note `npm update` floats the entire tree —
  it pulled in 119 package changes including major transitive jumps (`immer` 10 → 11) — so prefer
  targeted `overrides` plus `npm install --package-lock-only` for security-only work.
  CI already runs a `pip-audit` job in `300-test-codebase.yml`,
  which covers the Python side — check whether that job is passing before assuming the Python
  dependencies are implicated. A green `pip-audit` alongside 7 high advisories would point at the
  Node dependency tree. Prefer pinned versions over ranges when
  remediating security-sensitive dependencies.

---

## Phase 3 — Deployment readiness

Everything in this phase is gated on `REVIEW.md` blockers. The order below is the correct apply
order; do not reorder it.

### T-301 — Apply the AWS platform root (networking + VPC endpoints)

- **Priority:** High
- **Description:** The platform root `infra/terraform/environments/aws/{dev,prod}/platform/`
  creates the VPC, three-tier subnets, NAT, security groups, and nine VPC endpoints gated behind
  `var.enable_vpc_endpoints` (default `true`). It must be applied before the workload root, which
  consumes its outputs (VPC / subnet / security-group IDs).
- **Dependencies:** `REVIEW.md` → R-001, R-002. Blocks T-302.
- **Recommended action:** `terraform init` with the four `-backend-config` values from R-002, plan,
  review, apply. Confirm all nine endpoints come up before proceeding.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.
- **Notes for future engineers:** The nine endpoints and why each exists —

  | Endpoint | Type | Purpose |
  |---|---|---|
  | S3 | Gateway | Free; routes S3 traffic through the VPC |
  | DynamoDB | Gateway | Free; Terraform state locking |
  | Secrets Manager | Interface | ECS task secret injection |
  | CloudWatch Logs | Interface | ECS `awslogs` driver |
  | ECR API | Interface | Container image pulls |
  | ECR Docker | Interface | Container image pulls |
  | Bedrock Runtime | Interface | AI inference calls |
  | STS | Interface | IAM role credential exchange |
  | X-Ray | Interface | Trace segment submission |

  A dedicated security group (`${name_prefix}-sg-vpce`) allows HTTPS from the app and database
  tiers. The two Gateway endpoints are free; the seven Interface endpoints carry an hourly charge
  per AZ — that is the deliberate trade for keeping service traffic off the NAT gateway.

### T-302 — Apply the AWS workload root in module order

- **Priority:** High
- **Description:** The workload root composes the eight provider modules. They have a required
  order because of IAM and secret dependencies.
- **Dependencies:** T-301, plus `REVIEW.md` → R-004, R-005, R-006.
- **Recommended action:** Apply in this order:
  `identity → storage → database → observability → ai → runtime → compute → security`.
  The workload root reads platform outputs through variables populated from the platform state.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.
- **Notes for future engineers:** The platform state and workload state are separate state files
  by design, mirroring the Azure split. Cross-state values move as explicit variables, not remote
  state data sources — keep it that way; it is what makes the two roots independently
  destroyable.

### T-303 — Confirm Bedrock model IDs resolve in the target region

- **Priority:** Medium
- **Description:** The `ai` module's `model_ids` variable carries defaults that may not exist in
  every region. A model ID that is unavailable regionally fails at invoke time, not at apply time.
- **Dependencies:** `REVIEW.md` → R-005 (model access opt-in must be done first, otherwise the
  availability check reports a false negative).
- **Recommended action:** After the opt-in, list available foundation models in the deploy region
  and reconcile against the module defaults. Adjust the variable rather than the module.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.
- **Notes for future engineers:** If the platform keeps calling the external Azure OpenAI endpoint
  from AWS — as the superseded `migrate/` root does today — the `ai` module can be disabled
  entirely and the endpoint stays an environment variable. That is a fallback, not the target
  design.

### T-304 — Log Analytics workspace state migration, for already-deployed Azure environments only

- **Priority:** Low
- **Description:** The Log Analytics workspace (`<name_prefix>-log`) moved from the `compute`
  module (workload state) to the platform landing zone, removing a cross-state dependency. The
  code change is done, but in an environment that was already deployed the resource still
  physically lives in workload state. Applying without migrating state first makes workload want
  to **destroy** the workspace and platform want to **create** it — which deletes all historical
  log data.
- **Dependencies:** Only applies to an environment already deployed with the old layout. As of the
  last check no environment was deployed, so this is a no-op for the initial rollout.
- **Recommended action:** Follow the runbook below before the next apply in any affected
  environment. Run it **once per environment** (dev, then prod).
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.
- **Notes for future engineers:**

  **Why the workspace moved.** The workspace used to be created by the `compute` module, which
  lives in workload state. It moved to the platform landing zone so that platform-owned resources
  (firewall, NSGs, VNet flow logs) send diagnostics to a workspace in the same state that creates
  them, removing the cross-state dependency. The code change is done; in an already-deployed
  environment the resource still physically sits in workload state.

  **Preconditions**
  - Azure CLI authenticated with rights to the tfstate storage account.
  - `terraform` 1.14.x on PATH.
  - Both roots initialized against their real backends. The deploy pipeline does this; locally,
    `terraform init -backend-config=...` with the same keys the workflow uses — see
    `211-deploy-azure-split.yml`.
  - **Take a state backup first.**

  **State addresses**

  | | Address |
  |---|---|
  | Source (workload state) | `module.compute.azurerm_log_analytics_workspace.compute` |
  | Destination (platform state) | `azurerm_log_analytics_workspace.platform` |

  The Azure resource ID is unchanged — only which state file tracks it changes:
  `/subscriptions/<SUB>/resourceGroups/rg-<name_prefix>/providers/Microsoft.OperationalInsights/workspaces/<name_prefix>-log`

  **Procedure.** Replace `<env>` with `dev` or `prod`. Backend keys mirror the deploy workflow:
  platform = `<env>.terraform.tfstate`, workload = `<env>.workload.terraform.tfstate`.

  1. Back up both states:
     ```bash
     cd infra/terraform/environments/azure/<env>/workload
     terraform state pull > /tmp/backup-workload-<env>.tfstate
     cd ../platform
     terraform state pull > /tmp/backup-platform-<env>.tfstate
     ```
  2. Remove the workspace from workload state — do **not** destroy. `state rm` forgets the
     resource in Terraform without touching Azure; the workspace keeps running and retains its
     data:
     ```bash
     cd infra/terraform/environments/azure/<env>/workload
     terraform state rm 'module.compute.azurerm_log_analytics_workspace.compute'
     ```
  3. Import the existing workspace into platform state. `name_prefix` = `cna-<env>-scus`; get
     `<SUB>` from `az account show --query id -o tsv`:
     ```bash
     cd ../platform
     terraform import 'azurerm_log_analytics_workspace.platform' \
       "/subscriptions/<SUB>/resourceGroups/rg-<name_prefix>/providers/Microsoft.OperationalInsights/workspaces/<name_prefix>-log"
     ```
  4. Verify both plans are clean:
     ```bash
     cd ../platform && terraform plan    # workspace: NO changes. It WILL want to CREATE the new
                                         # flow-logs storage account + observability diagnostic
                                         # settings — expected and correct.
     cd ../workload && terraform plan    # NO destroy of the workspace. compute env now reads it
                                         # via data source; observability is app-only.
     ```
     **Stop and investigate if the platform plan wants to _create_ the workspace, or the workload
     plan wants to _destroy_ it** — that means the `rm`/`import` did not take.
  5. Apply platform first, then workload. Platform must apply before workload so the workspace and
     its outputs exist for the workload's `data.azurerm_log_analytics_workspace.platform` lookup.
     This matches the deploy order in `211-deploy-azure-split.yml`.

  **Also worth knowing**
  - The dedicated flow-logs storage account (`<name_prefix>flowlog`) and the firewall/NSG/flow-log
    diagnostic settings are **new** platform resources — no migration needed, they appear on the
    first platform apply.
  - Retention is 30 days in `platform/locals.tf` for both environments, reduced from prod's
    previous 90 during the FinOps pass. Reviewed and approved.
  - If you would rather not do state surgery, the alternative is accepting a one-time workspace
    recreation and the loss of log history. Not recommended for prod.

### T-305 — Verify the AWS parity claims against a live deployment

- **Priority:** Medium
- **Description:** The AWS stack is asserted to be at architectural parity with Azure across
  compute, database, edge/WAF, identity/KMS, secrets, storage, AI, tracing, observability, private
  networking, autoscaling, and VPC/networking. Every one of those claims is currently
  code-inspection only — nothing has been applied.
- **Dependencies:** T-302.
- **Recommended action:** After the first successful workload apply, walk the parity matrix
  capability by capability and record the result. Demote any capability that does not hold in
  practice from "complete" to a Phase 5 item.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.
- **Notes for future engineers:** The parity matrix as authored —

  | Capability | Azure | AWS |
  |---|---|---|
  | Compute (3 containers) | Container Apps | ECS Fargate + ALB |
  | Database | PostgreSQL Flexible Server | RDS PostgreSQL |
  | Edge/CDN + WAF | Front Door Premium + WAF | CloudFront + WAFv2 |
  | WAF Auth.js exclusions | Field-specific exclusions | Custom rules (query params, cookies, headers) |
  | Identity + KMS | Managed Identity + Key Vault RBAC | IAM roles + KMS CMK + GitHub OIDC |
  | Secrets | Key Vault | Secrets Manager |
  | Storage | Storage Account (blob) | S3 (artifacts + static site) |
  | AI model management | AI Foundry + `cognitive_deployment` | Bedrock inference profile + optional provisioned throughput |
  | Distributed tracing | Application Insights | X-Ray (daemon sidecar + sampling rules) |
  | Observability | Log Analytics + diagnostics + flow logs | CloudWatch log groups + metric filters + alarms + VPC flow logs |
  | Private networking | Private endpoints (storage, KV, AI) | VPC endpoints (9) |
  | Scale-to-zero | Container Apps `min_replicas=0` | Application Auto Scaling (CPU + memory + ALB requests) |
  | VPC/networking | VNet + NSG + subnets | VPC + security groups + 3-tier subnets + NAT |

---

## Phase 4 — Technical debt

### T-401 — Retire or reconcile the superseded `migrate/` Terraform root

- **Priority:** High
- **Description:** `migrate/` is a complete, standalone AWS Terraform root (VPC, ALB, ECS, RDS,
  S3, Secrets Manager, CloudFront + WAFv2, IAM, plus a PowerShell bootstrap script) that predates
  and duplicates `infra/terraform/{providers,environments}/aws/`. Two AWS deployment paths exist
  in one repository, with different naming, different IAM, and an obsolete OIDC thumbprint. This
  is the single largest source-of-truth conflict left in the repository.
- **Dependencies:** T-203 benefits from resolving this.
- **Recommended action:** Confirm `migrate/` is fully superseded, check the assessment-level IAM
  policies below against the current `identity` module, then delete the directory and its
  bootstrap script.
- **Status:** Done — the directory and its bootstrap script are deleted. The gate below was
  verified first: `infra/terraform/providers/aws/identity/main.tf` attaches all three
  assessment-level policies to the `github_deploy` role (`ReadOnlyAccess`, `SecurityAudit`,
  `AWSBillingReadOnlyAccess`, each partition-aware via `data.aws_partition`), plus the scoped
  `deploy_write` policy — so nothing the `migrate/` role granted is lost. The stale
  `.secrets.baseline` entries for `migrate/secrets.tf` and `migrate/terraform.tfvars.example`
  were pruned and the gating detect-secrets scan re-verified green. For R-002 (AWS bootstrap):
  `migrate/scripts/Initialize-Migration.ps1` last exists at commit `7a6b1fa` on `main` — read it
  from history (`git show 7a6b1fa:migrate/scripts/Initialize-Migration.ps1`), and remember its
  `iam.tf` neighbour carries the obsolete OIDC thumbprint T-203 says must not be copied forward.
  The IAM policy mapping and directory inventory preserved in the notes below stay here, as the only
  copy, until the owner chooses which pages come back into `docs/` (`REVIEW.md` R-032; T-601 is withdrawn).
- **Notes for future engineers:** The current stack supersedes `migrate/` on every axis: eight
  module boundaries mirroring Azure, split platform/workload state, VPC endpoints, X-Ray, Bedrock,
  and autoscaling. `migrate/` has none of those. Treat it as history, not as an alternative. The
  Azure→AWS service mapping it documented is the same one recorded under T-305, so it is not
  repeated here.

  **The part worth keeping — assessment-level IAM.** The `migrate/` deploy role carried three
  read-only policies giving the assessment engine the access it needs, deliberately mirroring the
  Azure reader roles. Verify the current `identity` module grants equivalents before deleting:

  | AWS policy | Azure equivalent | Purpose |
  |---|---|---|
  | `ReadOnlyAccess` | Global Reader | Enumerate all resources |
  | `SecurityAudit` | Security Reader | Security findings |
  | `AWSBillingReadOnlyAccess` | Billing Reader | Cost and usage for FinOps |

  Plus a scoped write policy for Terraform to manage NetworkEyes infrastructure. If the current `identity`
  module lacks the billing or security-audit grant, the AWS FinOps and security signals will come
  back empty at runtime rather than failing loudly at apply — check this explicitly.

  **What is in the directory.** A single flat Terraform root — `providers.tf` (Terraform + AWS and
  GitHub providers, S3 backend), `variables.tf`, `locals.tf`, `vpc.tf`, `security_groups.tf`,
  `alb.tf`, `ecs.tf`, `rds.tf`, `s3.tf`, `secrets.tf`, `cloudfront.tf`, `iam.tf`, `outputs.tf`,
  `terraform.tfvars.example` — plus `scripts/Initialize-Migration.ps1`, a bootstrap script that
  created the OIDC provider, deploy role, policies, S3 state bucket, DynamoDB lock table, and
  GitHub secrets in one pass. That bootstrap script is the closest thing the repository has to
  Azure's `000-bootstrap-backend.yml` for AWS, so read it before writing the AWS bootstrap
  (`REVIEW.md` → R-002) — but do not run it: it provisions the superseded topology, and its
  `iam.tf` contains the obsolete OIDC thumbprint called out in T-203.

### T-402 — Wire a type checker into dev dependencies and pre-commit

- **Priority:** Medium
- **Description:** The Python review (gate for #110) found neither `ty` nor `mypy` configured —
  no entry in dev dependencies and no `[tool.ty]` / `[tool.mypy]` section in `pyproject.toml`. The
  codebase is mid-migration toward stricter typing with no tool enforcing it.
- **Dependencies:** None.
- **Recommended action:** Add `ty` to the `dev` optional-dependency group and a corresponding
  `pre-commit` hook, then fix or explicitly ignore the initial findings in one pass so the check
  starts green.
- **Status:** Done 2026-12-20 — the tooling half is done and stays as described here; the rest (clearing the `ty`
  findings so the hook can gate) is tracked in T-410, not here. History: the "starts green" half was **not** achieved,
  and deliberately so. `ty>=0.0.72` is in the `dev` group with a `[tool.ty]` section in
  `pyproject.toml` (py311, `include = ["network_assessment"]`, vendored packs excluded, **no rule suppressed**),
  and a `ty` hook was **appended** to the existing `.pre-commit-config.yaml`, which already carried
  13 hooks across 4 repos (gitleaks, detect-secrets, ruff, ruff-format, and eight hygiene hooks
  including `mixed-line-ending --fix=lf` and `no-commit-to-branch --branch main`). The `ty` hook is
  `repo: local` / `language: system` so it runs the version pinned in the `dev` group; the existing
  remote hooks were left exactly as they were.
  `ty check network_assessment/` reports **96 diagnostics**, so the hook is registered at `stages: [manual]`
  rather than gating. Forcing it green would have meant widening ignore lists, which this item
  explicitly forbids; the backlog is tracked in T-410 instead and the hook becomes gating by
  deleting one line once that clears. Of the original 98, **45 are `unresolved-import` for packages
  that *are* declared dependencies** simply absent from the review container — environment
  artifacts, not defects.
  The first run immediately earned its keep: it found a **guaranteed `TypeError` in production
  code**, now fixed. `aws_discovery.py` called
  `store.write_audit_event(engagement_id, "aws", event={...})`, but that method takes
  `(engagement_id, event)` — so `"aws"` bound to `event` and the keyword raised
  `TypeError: got multiple values for argument 'event'`. It was the only call site, and it sits in
  the access-denied branch that fires whenever an account cannot be assumed, which is routine in
  org-wide discovery. The cloud label now travels inside the event dict, and
  `TestAccessDeniedAuditEvent` covers it using a **real** `EngagementStore` rather than a
  `MagicMock`, since a mock accepts any signature and would not have caught it. Verified by
  reverting the fix and watching the test fail.
- **Notes for future engineers:** `ruff` is already clean across `network_assessment/` (109 files formatted, all
  checks passing) with `select = E,W,F,I,B,C4,UP,S,N` and `target-version = "py311"`. Match that
  strictness posture. Do not widen ignore lists to make the first type-check run pass.
  `.pre-commit-config.yaml` already existed — an earlier note under T-406 claiming otherwise was
  wrong and has been corrected. Check before adding: it holds gitleaks, detect-secrets, ruff, and
  the pre-commit-hooks hygiene set. Note `mixed-line-ending --fix=lf` in particular, which rewrites
  CRLF to LF on commit; a number of tracked files are currently CRLF (`package.json`, several
  `.tf` and test files), so that hook and the tree disagree today.

### T-403 — Close the coverage gap on discovery orchestrator `run()` paths

- **Priority:** Medium
- **Description:** `[tool.coverage.report] fail_under = 80`. The Python review identified the
  discovery orchestrators' `run()` paths as the least-tested and highest-risk code in the package.
- **Dependencies:** None.
- **Recommended action:** Add unit coverage for the AWS and Azure discovery orchestrator entry
  points, including the error and retry branches, before adding further discovery features.
- **Status:** Done — a `TestRun` class was added to `tests/unit/test_aws_discovery.py` (9 cases) and
  `tests/unit/test_azure_discovery.py` (10 cases), taking both `run()` entry points from **zero**
  coverage to **100%**: `AWSDiscovery.run()` 21/21 statements, `AzureDiscovery.run()` 44/44,
  measured with the omit lifted (see T-408). Every cloud SDK collaborator is mocked, so no AWS or
  ARM call is made. Error and retry branches are covered as the notes below require: the AWS suite
  asserts `get_caller_identity` is actually retried once on `NetworkAssessmentRateLimitError` and that the retry
  budget is eventually exhausted, and that `NetworkAssessmentAuthError` propagates rather than yielding a silently
  empty topology. The Azure suite covers `validate_access` failing before any scan work, the
  network-only-Reader path where `subscriptions.get()` fails and discovery proceeds with the ID as
  the display name, `--resume` both skipping and not skipping, blocked subscriptions still being
  recorded and checkpointed, and the progress callback being driven. File-level coverage moved from
  32% → 37% (AWS) and 18% → 22% (Azure); the rest of those files is out of scope for this item.
  Recorded in [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** The same review found and fixed a runtime-breaking `with_retry`
  contract bug in the AWS discovery path — exactly the class of defect an orchestrator test would
  have caught. `tenacity` is already a dependency; assert on retry behaviour, not just the happy
  path.

### T-404 — Close the remaining boto3 / azure-mgmt consistency gaps

- **Priority:** Medium
- **Description:** The AWS and Azure discovery paths diverge in session/credential handling and
  error handling. The review fixed the breaking case and flagged the rest as consistency gaps
  rather than defects.
- **Dependencies:** T-403 (tests first makes the refactor safe).
- **Recommended action:** Bring the AWS discovery module's session construction, retry decoration,
  and exception mapping in line with the Azure module's conventions. No hardcoded region or
  account values in either path.
- **Status:** Closed as won't do (owner decision 2026-12-20) for what remains. The "no hardcoded region or account
  values" half was done; the exception-mapping half was **deliberately not done** (see below), and the owner decided
  on 2026-12-20 not to pursue it. The history follows.
  `aws_discovery.py` called `session.client("ec2", region_name="us-east-1")` in
  `_get_enabled_regions()`. `describe_regions()` must reach some enabled region before the region
  list is known, but the literal is wrong in the `aws-us-gov` and `aws-cn` partitions, where
  us-east-1 does not exist. It is now resolved by `_region_for_region_lookup()`, most specific
  source first: the session's own configured region (`AWS_REGION`, profile, or instance metadata),
  then the first explicitly requested region, then the new declared
  `DiscoveryOptions.region_lookup_endpoint` — overridable, and a last resort rather than an inline
  literal. Five tests in `TestRegionLookupEndpoint` cover the order and assert the resolved value
  actually reaches `session.client()`. A sweep of `network_assessment/` found no other inline region literal, no
  hardcoded account ID, and no inline Azure location; the only region literals remaining are the
  `_OPT_IN_REGIONS` set, which is a declared list, not a call-site value. The repository-wide rule
  is now written down in `README.md` → "Repository conventions".
  The other three asks were assessed and found to need no change: **retry decoration** is already
  identical (both modules use the same inline `with_retry()(fn)(...)` idiom — 7 AWS sites, 2
  Azure), and **session construction** is not meaningfully comparable, since a boto3 `Session` and
  an Azure credential/client pair are not analogous objects and each follows its own SDK's idiom.
- **Notes for future engineers:** This item said to converge on the Azure convention "because it is
  the older and more exercised path". For **exception mapping that is backwards, and it was
  deliberately not done.** AWS catches `botocore.exceptions.ClientError` and inspects the error code
  to separate `AccessDenied` from everything else; Azure uses a bare `except Exception` in roughly
  30 places. Converging AWS onto Azure would discard precise discrimination in favour of a catch-all
  that swallows genuine bugs — including the `with_retry` contract defect that prompted this item
  and T-403. Both paths already agree on what matters (raise `NetworkAssessmentAuthError`, with a message, using
  `from e`); AWS simply gets there more precisely. If this is revisited, the convergence should run
  the other way — narrow Azure's broad handlers toward AWS's — and that is a separate piece of work
  against a module at 22% coverage, so it needs tests first. Any behavioural change should be
  called out explicitly rather than landed silently.

### T-405 — Survey the scaffold/wiring gaps flagged during the dead-code sweep

- **Priority:** Low
- **Description:** The dead & stale code sweep (gate for #110) removed four verified-dead items
  from `apps/network-assessment-web/**` (221 lines) and surveyed `network_assessment/**` and `infra/**` without deleting
  anything further. The remaining findings were classified as wiring gaps and intentional
  scaffold rather than dead code, and were left in place deliberately.
- **Dependencies:** Best done after T-501, which closes the largest scaffold.
- **Recommended action:** Re-run the sweep once the AWS deploy path is functional. Anything still
  unreferenced at that point is genuinely dead and can be removed with confidence.
- **Status:** Done (2026-09-23) — sweep re-run now that the AWS deploy path is authored (the
  appliance's `210` is real; T-501/AWS T-101). Tools: `vulture network_assessment apps/network-assessment-api --min-confidence 80`
  and `knip` over `apps/network-assessment-web`. Removed as genuinely dead: `analysis/run-form.tsx`
  (`RunAnalysisForm`, unreferenced since the 2026-04-10 feature commit) and three npm dependencies
  with zero imports (`@azure/keyvault-secrets`, `clsx`, `tailwind-merge`). Classified and kept:
  `prisma/seed-local-admin.js` and `scripts/filter-shape-index.mjs` (knip cannot see the Dockerfile
  that runs them); the two unused CLI arguments in `network_assessment/cli/commands/diagram_cmd.py` and the unused
  `secret_name` in `network_assessment/core/auth.py` (Phase B/C scaffold, marked as such — the item says not to
  treat those as stale); and knip's 16 unused-export groups (`lib/ai-engine.ts`, `lib/image-update*.ts`,
  `lib/finops/prices.ts`, `lib/report-sections.ts`, `components/charts/chart-theme.ts`, …), which are
  module constants and helpers exported for tests and for the features that own them — exporting
  more than the app imports today is a wiring gap, not dead code, and each belongs to the feature
  that will consume it. Re-run both tools when a Phase lands; anything the new phase still leaves
  unreferenced is then dead.
- **Notes for future engineers:** The sweep confirmed no `TODO`/`FIXME` comment references a
  closed issue, and that the `Phase`/`SCAFFOLD` markers in the source are intentional. Do not
  treat those markers as stale on sight.

### T-406 — Guardrail scripts are untested and one silently passes from the wrong directory

- **Priority:** Medium
- **Category:** Technical debt / CI reliability
- **Description:** The `repository-guardrails` job runs three validators — `validate_module_deps.py`,
  `validate_shape_catalog.py`, `validate_documentation_model.py` — and none of them has a single
  test. Two concrete consequences were confirmed during review:
  1. `scripts/validate_module_deps.py` resolves its target as a **relative** path
     (`MODULES_DIR = Path("network_assessment/modules")`, line 12). Run from anywhere other than the repository
     root it finds no `module.yaml` files, prints `OK: 0 installed modules, all dependencies
     satisfied.` and exits 0. Reproduced: `cd /tmp && python3 <repo>/scripts/validate_module_deps.py`
     → exit 0. It passes in CI only because the job happens to start in the workspace root, so a
     green check does not prove the dependency graph was actually validated.
  2. `scripts/validate_documentation_model.py` (line 24) resolves its root from `__file__`
     (`Path(__file__).resolve().parent.parent`) and is therefore cwd-independent — the correct
     pattern. The three scripts should not disagree on something this basic.
- **Dependencies:** None. Best landed together with T-605 – T-607, which touch the same script.
- **Recommended action:**
  1. Change `validate_module_deps.py` to derive its root from `__file__`, matching
     `validate_documentation_model.py`, and make it fail rather than pass when the modules
     directory is missing or contains zero modules — "nothing found" is a broken invocation, not a
     clean bill of health.
  2. Add `tests/unit/test_guardrail_scripts.py` covering all three validators: a passing fixture, a
     violating fixture, and an assertion on the exit code. Build the fixtures in `tmp_path` and
     invoke each script as a subprocess so the test exercises the real entry point.
  3. Consider a local `pre-commit` hook (`repo: local`, `language: system`) for the three scripts so
     violations surface at commit time rather than at PR time.
- **Status:** Done — `validate_module_deps.py` now derives `MODULES_DIR` from `__file__` and fails
  when the modules directory is missing or holds zero `module.yaml` files, so "nothing found" is
  reported as a broken invocation instead of a clean bill of health. `tests/unit/test_guardrail_scripts.py`
  covers all three validators (22 cases) — passing and violating fixtures built in `tmp_path` and
  invoked as subprocesses, including an explicit cwd-independence test that reproduces the original
  defect. The `pre-commit` hook in recommended action 3 was not added; see the notes below.
  Recorded in [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** All three scripts follow the same shape — a `validate()`/`main()`
  returning a bool/int and `sys.exit()` in `__main__` — so one parametrised test can cover them.
  The stream inconsistency noted here was closed by T-607; all three now report failures on
  `stderr`. The `pre-commit` hook (recommended action 3) was left undone, but the reason
  recorded here originally was **wrong**: it claimed the repository has no
  `.pre-commit-config.yaml`. It does, and always did — 13 hooks across 4 repos. Adding the three
  guard scripts to it is a small, still-open follow-up, not a new-file decision. `validate_shape_catalog.py` is covered only by a
  "still passes against this repository" assertion; it reads a hardcoded catalog path and has no
  fixture seam, so a violating-fixture test for it needs a small refactor first.

### T-407 — The AWS Terraform has no `fmt` or `validate` coverage in CI

- **Priority:** Medium
- **Category:** CI coverage / infrastructure
- **Description:** No workflow runs `terraform fmt -check` or `terraform validate` against
  `infra/terraform/providers/aws/**` or `infra/terraform/environments/aws/**`. Grepping the
  workflows for `terraform init|validate|fmt` returns only Azure roots (`350-drift-dev.yml`,
  `360-drift-prod.yml`, `211-deploy-azure-split.yml`, `000-bootstrap-backend.yml`); the sole
  AWS-targeting workflow, `212-deploy-aws-split.yml`, fails fast before Terraform runs. The
  practical consequence was hit directly while closing T-202: a change to three AWS `variables.tf`
  files could not be checked by any tooling, in CI or locally, and had to be verified by a
  hand-rolled brace-balance script. 90 resources across eight modules are currently unlinted.
- **Dependencies:** None. Deliberately independent of `REVIEW.md` R-001 – R-003 — `fmt` and
  `validate` need neither an AWS account nor credentials, unlike `plan`.
- **Recommended action:** Add a job to `300-test-codebase.yml` that runs `terraform fmt -check
  -recursive` over `infra/terraform/` and `terraform init -backend=false && terraform validate`
  for each AWS root. `-backend=false` is the important flag: it makes validation possible with no
  state backend, which is exactly the situation until R-002 is resolved.
- **Status:** Done — a `terraform-checks` job was added to `300-test-codebase.yml`, so both checks
  now run on every push and PR. `terraform fmt -check -recursive infra/terraform/` covers **both**
  clouds (formatting needs no provider download), and `terraform validate` runs per AWS root after
  `terraform init -backend=false`, which is what makes it possible before the R-002 state backend
  exists. The loop reports each root under its own `::group::` and accumulates failures so one bad
  root does not mask the others.
  Closing this also required fixing four **pre-existing** `fmt` violations that would have turned
  the new job red immediately — all pure alignment, none introduced by recent work:
  `environments/aws/{dev,prod}/workload/main.tf` (an `enable_xray` assignment),
  `providers/aws/observability/variables.tf` (the `alarm_thresholds` object), and
  `providers/aws/security/locals.tf`. Verified with a real `terraform` 1.9.8 binary: `fmt -check
  -recursive` is now clean across `infra/terraform/`, and LF endings are unchanged.
  **`validate` was attempted, failed, and was removed** — see T-409. The first version of this job
  ran `terraform validate` per AWS root after `init -backend=false`. It failed on its first CI run
  (check run 95481918579 on commit `cc3c9db`) and the cause could not be determined: the Actions
  API returns 403 for this automation, and the egress policy blocks `registry.terraform.io`, so the
  failure could be reproduced neither by reading the log nor by running it locally. `fmt` was
  re-verified clean at that exact commit with a real terraform 1.9.8 binary, which is how the
  failure was isolated to the validate step. Only `fmt` shipped; the job is `terraform-fmt`.
- **Notes for future engineers:** Do not fold this into 212 — that workflow is `workflow_dispatch`
  only and fails fast by design, so validation placed there would never run. It belongs in the
  push/PR test pipeline. Note also that the Azure roots would benefit from the same `fmt -check`
  sweep; scope it to `infra/terraform/` as a whole rather than AWS alone.

### T-408 — The discovery orchestrators are omitted from coverage on a false premise

- **Priority:** Medium
- **Category:** Test integrity / CI
- **Description:** `[tool.coverage.run] omit` in `pyproject.toml` excludes
  `network_assessment/modules/network/discovery/aws_discovery.py` and `azure_discovery.py`, with the comment
  *"require live AWS/Azure API calls against real tenants. Covered by integration tests run against
  sandboxed tenants."* That premise is false: `tests/unit/test_aws_discovery.py` and
  `test_azure_discovery.py` already exercise both modules entirely with `MagicMock`/`patch` and make
  no network call, and T-403 has now added 19 more such tests. The consequence is that the
  `fail_under = 80` gate has never measured 1,542 statements — the code T-403 itself calls "the
  least-tested and highest-risk in the package". A regression in either file cannot fail CI on
  coverage grounds.
- **Dependencies:** None, but see the measured cost below before acting.
- **Recommended action:** Removing the two `omit` entries today would take total coverage from
  **84% to 67%** and fail the 80% gate by 13 points (measured across the full suite: 4,240 → 5,782
  statements, 697 → 1,912 missed). Closing that needs roughly **760 further covered statements**
  across the two files. Land it incrementally: keep the entries, drive per-file coverage up with
  mocked tests in the style T-403 established, and remove each `omit` line once its file clears
  ~80% on its own. Do not remove them in one step and lower `fail_under` to compensate — that
  weakens the gate for the whole package to accommodate two files.
- **Status:** Done — **both files are covered and both `omit` lines are gone.**
  46% → **98%** (380 statements, 6 missed), via 46 new tests in `tests/unit/test_aws_discovery.py`
  covering the collectors that had none: `_assume_role`, `_list_org_accounts`,
  `_get_enabled_regions`, `_discover_region`, `_collect_vpcs`, `_collect_igws`, `_collect_peering`,
  `_collect_nacls`, `_collect_tgws`/`_collect_tgw_attachments`, `_collect_dx`,
  `_collect_vpn_gateways`, `_collect_network_firewalls`, `_collect_waf_web_acls`, and
  `_discover_account`. All mocked; no network call. With it measured, the package gate **rises**
  84% → **87.5%**, because the file now sits above the package average.
  **It found a real bug, which is the argument for the whole item.** `_collect_tgw_attachments`
  derived the attachment type as `AttachmentType(raw.replace("-", "_"))`. AWS returns six values
  for `ResourceType`, and that transform mislabelled two of them: `direct-connect-gateway` became
  `direct_connect_gateway` and `tgw-peering` became `tgw_peering`, neither an enum member, so both
  fell through the `except ValueError` to `AttachmentType.VPC`. Every Direct Connect gateway
  attachment on a Transit Gateway was silently recorded as a VPC attachment — wrong in the
  topology, in the diagrams, and in any rule counting VPC attachments. Replaced with a declared
  `_TGW_ATTACHMENT_TYPES` mapping covering all six wire values, and an unmapped value now logs a
  warning naming itself instead of failing silently. Parametrized over every value AWS returns.
  **`azure_discovery.py` is done too: 22% → 85%** (1,189 statements, 178 missed), across five
  batches — the module helpers and subnet classifier; `_init_credentials`, `validate_access`, and
  the subscription listing; `_collect_management_groups`; `_discover_subscription` itself (the
  largest single block, including the fault-isolation contract that one failing collector must not
  lose the subscription); the five phase-2 scans; the resource collectors; and the Azure Monitor
  metrics group with its aggregation helpers.
  **Both `omit` entries are gone and the gate now measures all 1,569 statements.** Package
  coverage went *up*, 84% → **87%**, because both files landed above the package average — the
  13-point shortfall the original estimate predicted never materialised, since it assumed the
  files stayed at their then-current coverage.
  A reusable `_Arm` test double carries the Azure work: the collectors read optional attributes
  directly and coerce them (`int(x or 4)`), so a bare `MagicMock` is the wrong shape —
  `int(MagicMock())` raises. `_Arm` returns `None` for anything not set, which is what the SDK
  does for an unpopulated field.
- **Notes for future engineers:** To measure honestly while the entry is still in place, run
  pytest with `--cov-config` pointing at a copy of the config with the line deleted; that is
  how the figures above were obtained. Also correct the misleading comment when the entries go —
  and note the same block omits `network_assessment/diagram_engine/diagrams_generator.py` and the diagram modules
  for a *genuine* reason (they need the graphviz binary), so do not delete the block wholesale.

### T-409 — `terraform validate` for the AWS roots: failed on first run, cause unknown

- **Priority:** Medium
- **Category:** CI coverage / infrastructure
- **Description:** T-407 originally added `terraform validate` for each AWS root, run after
  `terraform init -backend=false`. It **failed on its first CI execution** (check run 95481918579,
  commit `cc3c9db`, PR #155) and was removed so the rest of that work could land; only
  `terraform fmt -check` shipped. The failure is genuinely undiagnosed, not merely unfixed. Two
  independent walls prevented diagnosis from the authoring environment: every GitHub Actions and
  Checks endpoint returns `403 Resource not accessible by integration` (job logs, check-run detail,
  annotations), and the session egress policy rejects `registry.terraform.io:443` and
  `checkpoint-api.hashicorp.com:443` at CONNECT, so `init` cannot resolve providers locally either.
  `terraform fmt -check -recursive` was re-run against that exact commit with a real terraform
  1.9.8 binary and was clean, which isolates the failure to the validate step rather than the
  formatting one.
- **Dependencies:** None, but the first step needs someone who can read the Actions log.
- **Recommended action:** Read the failing step's output and split on what it says.
  1. **If `init` could not reach the registry** — the runner has the same egress restriction. The
     fix is a provider mirror or committed lock files, not a Terraform change. Note the AWS roots
     carry **no `.terraform.lock.hcl`** at all, while every Azure root does; that asymmetry is the
     first thing to check, since it means the AWS roots must resolve `hashicorp/aws ~> 5.0` fresh
     on every init.
  2. **If `validate` reported config errors** — they are real defects in roots that have never been
     validated by anything, and should be fixed root by root before the step is restored.
  Restore the step in `300-test-codebase.yml` once it passes; the removed version is in this
  repository's history on commit `cc3c9db`.
- **Status:** Done — diagnosed as case 2 (real config errors), fixed, and the validate step
  restored. The original failure's check-run annotations (readable via the REST checks API even
  where the Actions log endpoints are not) named exactly the two failing roots: **both workload
  roots and neither platform root** — which by itself ruled out a registry/egress cause, since
  `init` had to succeed for the platform validates to pass. Reproduced locally with terraform
  1.9.8 and providers resolved from `releases.hashicorp.com` / GitHub releases into a filesystem
  mirror (the registry itself is still egress-blocked from the authoring environment). Two real
  defects, both in modules only the workload roots consume:
  1. `providers/aws/runtime/variables.tf:2` — the `name_prefix` variable's *description* embedded
     an unescaped `${name_prefix}`, which HCL parses as an interpolation inside a variable block:
     "Variables may not be used here", failing `init` before validate even ran. Escaped to
     `$${name_prefix}`. A sweep found no other unescaped `${…}` in any description; the other
     hits are legitimate `${var.*}` interpolations in resource arguments.
  2. `providers/aws/ai/main.tf:59` — `aws_bedrock_inference_profile.chat` set
     `type = "APPLICATION"`, an attribute the provider marks read-only (a profile you create is
     APPLICATION by definition; SYSTEM_DEFINED ones are AWS-managed and only referenced). Removed,
     with a comment recording why.
  After both fixes, all four roots validate clean (`Success! The configuration is valid.`) on
  terraform 1.9.8 with hashicorp/aws 5.100.0, hashicorp/time 0.14.1, hashicorp/random 3.9.0, and
  integrations/github 6.6.0, and `terraform fmt -check -recursive` stays clean. The
  `Terraform validate (AWS roots)` step is restored to the `terraform-checks` job in
  `300-test-codebase.yml`, per-root with `::group::` output and an error naming any failing root.
  **Still open (small follow-up):** the lock files. `terraform providers lock` needs
  `registry.terraform.io`, which the authoring environment cannot reach, so the four AWS roots
  still carry no `.terraform.lock.hcl`. Generate them from a machine with registry access (the
  self-hosted runner qualifies) with
  `terraform providers lock -platform=linux_amd64` per root — pinning matches the Azure roots and
  the pinned-dependency standard.
- **Notes for future engineers:** Do not restore the step without first reproducing a green run —
  it blocks every PR when red, which is why it was pulled rather than left failing. Generating the
  lock files (`terraform providers lock` for the four AWS roots) is worth doing regardless of the
  outcome: it pins provider versions for supply-chain reasons, matching what the Azure roots
  already do, and it is the standard of preferring pinned versions in security-sensitive
  dependencies.

### T-410 — Clear the 96 `ty` findings so the type check can gate

- **Priority:** Medium
- **Category:** Type safety
- **Description:** T-402 wired `ty` but could not make it green. `ty check network_assessment/` reports 96
  diagnostics, so the pre-commit hook sits at `stages: [manual]`. Breakdown of the 53
  non-import findings at the time of writing: `unresolved-attribute` 22, `invalid-argument-type`
  17, `unknown-argument` 3, `invalid-parameter-default` 2, and one each of `unsupported-operator`,
  `pydantic-discarded-extra-argument`, `parameter-already-assigned` (**fixed** under T-402 — it was
  a real `TypeError`), `no-matching-overload`, `missing-argument`, `invalid-type-form`,
  `invalid-return-type`, `invalid-raise`, and `invalid-assignment`. Concentrated in
  `aws_discovery.py` (10), `azure_discovery.py` (8), `analysis_engine.py` (8), and `cli/publish.py`
  (7). The remaining ~43 are `unresolved-import` for declared-but-uninstalled packages, which
  resolve wherever the dependencies are actually present.
- **Dependencies:** None. Best done after T-403-style tests exist for whatever is touched, since
  several fixes are in modules at 22–37% coverage.
- **Recommended action:** Work rule by rule, not file by file — `unresolved-attribute` is the
  largest group and the most likely to hide genuine bugs of the kind already found. Two worth
  starting with: `analysis_engine.py:1428` reads `.vnet_id` off `AzureVirtualNetworkGateway`, which
  has no such attribute, and `core/throttle.py:78` can `raise last_exc` while it is still `None`
  (currently unreachable, but only by accident of the loop's structure). When the count reaches
  zero, delete the `stages: [manual]` line from the `ty` hook so it gates.
- **Recount 2026-11-13 (HCW-HybridCloudWorks#1707):** with every extra installed (`uv run --locked --all-extras ty
  check`, CPython 3.15.2, `ty` 0.0.98 from `uv.lock`; `pyproject.toml` asks for `ty>=0.0.91`), the count is **14**, not
  2: the two T-413 `project.agents` lines, plus `invalid-argument-type` in `analysis_engine.py:212`,
  `chat_agent.py:607,629`, the engine's `discovery/resource_graph.py:546`, `normalize/resource_graph.py:869` and
  `rules/registry.py:468`; `invalid-assignment` in `rules/registry.py:387`; `unresolved-attribute` in the engine's
  `discovery/resource_graph.py:566` and `azure_discovery.py:1874`; `invalid-attribute-override` in
  `core/findings_schema.py:111`; `import-not-found` (`ManagementGroupsAPI`) in `azure_discovery.py:398`; and
  `no-matching-overload` in `azure_discovery.py:2287`. Not yet worked out which come from the newer `ty` and which from
  newer SDK stubs or code; the status below no longer holds until they are triaged. The `.pre-commit-config.yaml`
  comment above the `ty` hook no longer gives a count and points here.
- **Status:** Open again since the 2026-11-13 recount above: **14** diagnostics, 12 of them not yet triaged. Until that recount it read "Done bar an external blocker — **98 → 2**", the 2 being the T-413 SDK
  stub artifact described at the end of this entry, not project defects. The one remaining change
  (dropping `stages: [manual]` so the hook gates) is blocked on the `azure-ai-projects` SDK
  shipping a resolvable annotation; the unblock condition is written out below. The narrative that
  follows is the full record of how the count came down.
  Measured 98 → **49** in a bare container, and **24**
  once the declared dependencies are actually installed. Thirty fixed, each a real defect rather
  than a style nit:
  `analysis_engine.py` used the builtin `callable` in a type expression (not a type at all) and
  `options: AnalysisOptions = None`; `render_pipeline.py` had the same `= None` on a non-Optional
  parameter, plus `Path("engagements") / self.store.engagement_id` where `engagement_id` is
  `str | None` — that path now raises a `ValueError` naming the missing input instead of an opaque
  `TypeError`; `technical_report.py` called `.startswith()` on `Finding.resource_type`, which is
  `str | None` with default `None`, in two places; and `core/throttle.py` could `raise last_exc`
  while it was still `None` (unreachable today, but only by accident of the loop's shape — it now
  falls through to an explicit `RuntimeError`). Verified behaviourally, not just by re-running the
  checker: `with_retry` still retries then succeeds, both `__init__`s still default correctly, and
  `_output_dir()` raises `ValueError` rather than `TypeError`.
  Three further defects fixed in a second pass, both of the same shape as the T-402 bug — a store
  method called with arguments that do not match its signature, hidden because the tests mock the
  store:
  `aws_discovery.py` called `write_discovery_checkpoint(engagement_id, "aws", account_id=...,
  data=...)`, but that method takes `(engagement_id, platform, account_or_sub_id, data)`. Passing
  `account_id=` raised `TypeError: got an unexpected keyword argument 'account_id'` **inside the
  per-region loop**, so the first region of the first account aborted AWS discovery and no
  checkpoint was ever written. Azure's equivalent call was always correct. Now positional, with
  `TestRegionCheckpointWrite` covering it against a real `EngagementStore` — verified by reverting
  the fix and watching the test fail.
  `AzureSubnet` had no `subnet_type` field while the discovery path already passed one, so Pydantic
  (which defaults to discarding extras) **silently threw away every classification
  `_classify_subnet()` computed** — a function that exists for no other purpose. The field is now
  declared with a `SubnetType.UNKNOWN` default, so checkpoints written before it existed still
  deserialise, and the value survives the JSON round-trip the checkpoint path uses. Note the AWS
  `Subnet` model always had this field; only the Azure model was missing it.
  A third pass found the most fundamental one yet: **`EngagementStore.init()` and `save()` could
  never run.** Both called `config.model_dump(mode="json", default=str)`, and Pydantic v2's
  `model_dump` has no `default` parameter, so both raised
  `TypeError: BaseModel.model_dump() got an unexpected keyword argument 'default'` — an engagement
  could not be created or persisted at all. The argument was redundant as well as invalid:
  `_atomic_write` already passes `default=str` to `json.dump`, and `mode="json"` already renders
  datetimes and enums. Dropping it makes the whole `init` → `save` → `load` cycle work.
  `tests/unit/test_persistence.py` is new — `EngagementStore` had **no test file at all**, which is
  precisely why three separate signature bugs survived a green suite. Ten tests, all against a real
  store on `tmp_path`, including explicit guards that the two previously-wrong call shapes now raise
  `TypeError`.
  Also corrected an error introduced earlier in this same item: `progress_callback` was annotated
  `Callable[[str], None]` on a guess, but `cli/analyze.py` passes
  `progress(cloud, current, total, label)`. The annotation is now
  `Callable[[str, int, int, str], None]`, which removes the two
  `too-many-positional-arguments` findings that annotation had itself created.
  A fourth pass fixed two more genuine crashes:
  `analysis_engine._check_azure_peering_gateway_transit()` read `gw.vnet_id`, which
  `AzureVirtualNetworkGateway` does not have — the model carries `subnet_id`. The rule raised
  `AttributeError` for any subscription that actually had a gateway, so it only ever "worked" when
  the gateway list was empty and the short-circuit skipped it. An ARM subnet id nests under its VNet
  id (`<vnet_id>/subnets/<name>`), which is the real link; `TestAzurePeeringGatewayTransit` covers
  the no-raise case, suppression by a local gateway, and that a gateway in a *different* VNet does
  not count.
  `technical_report._build_context()` called `sorted()` over a set of `Finding.account_id`, which is
  `str | None`. One finding without an account id raises
  `TypeError: '<' not supported between instances of 'str' and 'NoneType'` — reproduced directly.
  Both comprehensions now filter falsy ids.
  A fifth pass closed the Optional-narrowing group, which was six findings sharing one shape.
  `AWSDiscovery._mgmt_session` is `Session | None` because it does not exist until `run()` creates
  it, so every per-account helper dereferenced a possibly-`None` session. A `_mgmt` property now
  narrows it once and raises a named `RuntimeError` instead of letting it surface as
  `AttributeError: 'NoneType' object has no attribute 'client'` several frames deeper. Both
  discovery `run()` methods also took `self.store.engagement_id` — `str | None` — straight into
  models that require `str`; they now fail early with a `ValueError` naming the fix, matching the
  guard added to `render_pipeline._output_dir()`. And `PortalGenerator._filesizeformat` divided its
  own `int` parameter into a float; it uses a local `float` now.
  **Known false positive, deliberately not "fixed":** `cli/publish.py:173,176` reports
  `generate_presigned_url` / `generate_sas_token` missing on the `S3Deployer | AzureBlobDeployer`
  union. The code is correct — `--cloud` is a `click.Choice(["aws", "azure"])`, and the branch that
  selects the method matches the branch that built the deployer. The checker simply cannot tie
  `cloud` to the deployer's type. Narrowing it properly needs the two lazily-imported classes in
  scope at the call site; do that as a small refactor if the noise becomes annoying, not by
  suppressing the rule.
  A sixth pass applied the same narrowing pattern to Azure and cleared the tail.
  `AzureDiscovery._credential` and `._sub_client` start as `None` until `_init_credentials()` runs;
  `_cred` and `_subs` properties now narrow them across **17** read sites. `DiagramExporter`'s
  `_drawio_bin` is `str | None` and would have reached `subprocess.run` as `argv[0]`; it now raises
  `ExportPipelineError` naming the condition. `AnalysisEngine.run()` got the same `engagement_id`
  guard as the two discovery paths. `RenderPipeline` now requires a bound store **at construction**:
  `DeliverableManifest` is a plain dataclass with no validation, so a `None` id was being written
  into the manifest as `null` rather than rejected — the guard moved up from `_output_dir()`, which
  had been enforcing the same invariant one step too late. `render_tgw_topology` claimed
  `-> dict[str, Path]` while actually nesting TGW id → format → Path, unlike its siblings which
  render one diagram each; the annotation now matches (it has no callers today, so nothing broke).
  `_dedup_key` was widened to `str | None`, which is what it always accepted.
  **Noticed, not fixed:** `_dedup_key(None, None)` returns the literal `"None:None"`, so any two
  findings that both lack `rule_id` *and* `resource_id` collide and the second is silently
  deduplicated away. Both fields are Optional on `Finding`. Whether such a finding should exist at
  all is a schema decision rather than a typing one, so it is left here rather than papered over.
  **The count was finally measured honestly.** Running `pip install -e .` and re-checking drops the
  total to **24**, because all nine declared-but-uninstalled packages resolve. What remains is
  **15 `unresolved-import`, every one of them an *undeclared* dependency** (T-414), and just **8**
  real findings: the two T-412 engine writes, four in `foundry_agent_client.py` against an SDK API
  that does not exist (T-413 — invisible until the dependency was installed), a `dict` variance
  issue in the drawio MCP client, and an `EncyclopediaReportRenderer.render` parameter typed
  `list[Finding | dict]` where callers pass `list[Finding]`.
  T-414 is now done, which took the count to **8**, then T-413 to **6**. Measure in an environment
  with dependencies installed; a bare container overstates the count fourfold.
  **The tail is now cleared — 6 → 2.** Four fixes, none of them suppressions:
  1. `DrawioMCPClient.search_shapes` built its payload as an unannotated literal, which infers
     `dict[str, str | int]`; `dict` is invariant, so it did not satisfy `_post`'s
     `dict[str, object]`. Annotated `dict[str, object]`, matching its sibling `create_diagram`,
     which already did this.
  2. `EncyclopediaReportRenderer.render` / `.render_html` / `build_encyclopedia_context` declared
     `findings: list[Finding | dict]` and every caller passes a homogeneous `list[Finding]` —
     rejected for the same invariance reason. All three now take `Sequence[Finding | dict]`, which
     is covariant and is all the code needs: the parameter is only iterated
     (`[normalize_finding(f) for f in findings]`), never mutated.
  3. `RenderPipeline.run()` re-read `self.store.engagement_id` (`str | None`) instead of the
     `self.engagement_id: str` the constructor guard already narrowed, throwing the narrowing away
     at five sites. All five now read the narrowed attribute.
  4. The **two T-412 engine writes are implemented**, not guarded — see that item. Implementing
     `write_deliverable_manifest` is what surfaced (3): the argument type could not be checked
     while the method did not exist.
  **Remaining: 2, both the T-413 stub artifact** — `project.agents` at
  `foundry_agent_client.py:133,159`. `AIProjectClient.agents` is annotated
  `-> AgentsClient  # type: ignore[name-defined]` in the SDK because its companion class is
  imported lazily, so the checker cannot resolve the return type. Verified at runtime that the
  attribute and its `threads`/`messages`/`runs` children all exist. There is no structural fix that
  is not a contortion around working code, so the hook stays non-gating until the SDK ships a
  resolvable annotation. **Unblock condition:** when `ty check` reports 0, delete the
  `stages: [manual]` line from the `ty` hook in `.pre-commit-config.yaml` and update the comment
  above it — that is the entire remaining change.
- **Notes for future engineers:** Do not close this by widening ignore lists or adding
  `# type: ignore` — T-402 is explicit on that point, and the two bugs already found are the
  argument for taking the findings seriously.

### T-411 — Triage the 446 `detect-secrets` findings and close the secret-scanning gap

- **Priority:** High
- **Category:** Security
- **Description:** Three related problems, found while wiring pre-commit under T-402.
  1. **`.secrets.baseline` was corrupt** and had been for some time — invalid JSON, a `]` where a
     `}` belonged on the `TwilioKeyDetector` entry, which broke the `plugins_used` array. Any tool
     reading it failed with *"Unable to read baseline"*. **Fixed** under T-402.
  2. **The corrupt baseline silently broke the commit-time hook.** `detect-secrets` *is* wired in
     `.pre-commit-config.yaml` and has been, so the practical effect of (1) was that the hook
     failed with *"Unable to read baseline"* for anyone who ran `pre-commit install` — a broken
     control rather than a missing one, which is worse, because the config reads as protected.
  3. **`detect-secrets` is not in CI.** It runs at commit time only. The CI `secret-scan` job uses
     `gitleaks`, and that job is `continue-on-error: true` (it needs a paid licence on private
     repos), so no secret scan can currently fail a build. `README.md`'s claim that both "run on
     every commit and CI push" is accurate for commits and overstated for CI.
  With a readable baseline, the first scan reports **446 findings across 325 files**, none ever
  triaged. 367 come from the vendored `.claude/` and `.agents/` packs — third-party security
  documentation full of example tokens — and the pre-commit hook already excludes those and
  a since-removed build-manifest directory (its image digests tripped the hex-entropy detector),
  leaving **31 project findings**. By type across the whole scan: Secret Keyword 279, Hex High
  Entropy String 127, Basic Auth Credentials 16, AWS Access Key 16, JSON Web Token 3, Private Key
  2, IBM Cloud IAM Key 2, Slack Token 1.
- **Dependencies:** None.
- **Recommended action:** Triage the 31 project findings by hand — they look like Terraform
  variable names, `.env.example` / `terraform.tfvars.example` placeholders, and test fixtures, but
  *look like* is not good enough for a category that includes "AWS Access Key" and "Private Key".
  Audit each, then record the verdicts with `detect-secrets scan --baseline .secrets.baseline` and
  `detect-secrets audit .secrets.baseline`. The existing hook gates already — it just could not
  read the baseline — so once the baseline is honest, verify `pre-commit run detect-secrets
  --all-files` passes. Separately, decide the `gitleaks` question: either license it so the CI
  job can drop `continue-on-error`, or stop presenting it as a build-blocking control.
- **Status:** Done — audited by hand, **no real secret found**, and the control now gates. 2026-10-10: the vendored packs moved out of version control to `local/agent-config/` (gitignored) when the Core lineage was restored into `HCW-NetworkEyes_App`; the exclusions now name `local/`.
  **One correction to the description above:** the hook did *not* exclude the vendored packs. Its
  only exclusion was `^\.env\.example$`, so all 8,480 vendored files were in scope. That is why
  the finding count was unmanageable. Excluding `.claude/`, `.agents/`, `.codex/`, and
  the build-manifest directory — the same directories `pyproject.toml` excludes from ruff and
  `validate_documentation_model.py` excludes from the documentation model, on the same grounds —
  takes the count from **446 to 33**. `.env.example` is deliberately no longer excluded: excluding
  it meant a real credential pasted into the template would never be caught, so its placeholders
  are recorded in the baseline instead, which still catches anything new.
  **All 33 audited individually. Every one is a false positive.** By class:

  | Class | Count | Examples |
  |---|---|---|
  | Placeholders in `.example` templates | 8 | `apps/network-assessment-web/.env.example`, `migrate/terraform.tfvars.example` — `change-me-…`, `your-…-secret`, `generate-with-openssl-rand-base64-32`, `sk-...` |
  | Secret **names**, not values | 9 | Key Vault secret names in both `workload/main.tf` roots; `$keyVaultSecret = "cna-azure-openai-endpoint"`; `"DOCKERHUB" + "_USERNAME"`, a name built by concatenation specifically to dodge scanners |
  | References to a secret store | 6 | `${{ secrets.* }}` env bindings; `DB_URL=$(terraform output -raw …)`; the Secrets Manager ARN wildcard in `aws/identity/locals.tf` |
  | Connection strings built from variables | 3 | `aws/runtime/main.tf:19`, `migrate/secrets.tf:14`, and a `description` in `azure/runtime/variables.tf` showing the DSN *format* |
  | Test fixtures | 5 | `test_auth.py` (`"super-secret"`, `"my-secret"`, `"s"`), `test_aws_discovery.py` (`"example-secret-not-real"`, `"b"`) |
  | Local-dev / CI throwaway values | 3 | the `devpassword@localhost` DSN in both `.env.example` files; `test:test@localhost` plus `ci-smoke-secret-not-real` in the 200 smoke test |
  | A checksum | 1 | `scripts/bootstrap-runner.sh:50` — the SHA-256 of the runner tarball, verified at line 177. A supply-chain control, the opposite of a secret |

  **The 16 "AWS Access Key" and 2 "Private Key" findings that made this High priority are all in
  the vendored packs**, not in project code — they are example keys in third-party security
  documentation. No project file produced a finding of either type.
  **The control was verified working, not merely quiet.** A green scan is exactly what a broken
  hook looks like, which is how problem (2) above survived. `detect-secrets-hook` exits 0 against
  the audited baseline, and exits 1 with `Potential secrets about to be committed` when a canary
  file containing an AWS-shaped key is added. The canary was removed afterwards.
  **Problem (3) is closed too.** A gating `detect-secrets` job was added to
  `300-test-codebase.yml`. It runs the hook *through pre-commit* rather than invoking
  `detect-secrets` directly, so the exclusion list lives in exactly one place instead of being
  restated in the workflow and drifting. The `gitleaks` job stays `continue-on-error` — that is a
  licensing constraint, not a choice — but the repository now has a secret scan that can fail a
  build. `README.md` said both "run on every commit and CI push"; it now states which one gates and
  which is advisory.
  **Still open (deliberately):** the per-finding `is_secret: false` labels are *not* set in the
  baseline. `detect-secrets audit` is interactive-only — there is no non-interactive labelling
  mode — and when driven headlessly it offered only `(s)kip/(b)ack/(q)uit`, because the baseline
  stores hashes rather than values and it could not render a verdict prompt. Rather than risk
  mislabelling security data, the verdicts are recorded in the table above, which is reviewable in
  version control rather than buried in JSON. Anyone who wants the labels in the file can run
  `detect-secrets audit .secrets.baseline` at a terminal.
  **The `gitleaks` licensing question is still a decision for the repository owner** — see the
  recommended action. It is no longer urgent now that detect-secrets gates.
- **Notes for future engineers:** Do **not** close this by regenerating the baseline in one step —
  that marks all 446 as reviewed without anyone having reviewed them, which is worse than the
  current state because it looks clean. The baseline is an audit record, not a suppression file.
  That instruction was followed: the baseline covers only the 33 findings in the table above, each
  inspected individually, and the 413 vendored findings are *excluded by path* rather than
  laundered through the baseline as if reviewed.

### T-412 — `network-assessment analyze`, `network-assessment report`, and `network-assessment publish` call EngagementStore methods that do not exist

- **Priority:** High
- **Category:** Correctness / broken feature
- **Description:** Three CLI commands call **ten methods that are absent from `EngagementStore`**.
  Confirmed by `hasattr` against the real class, not inferred: the class defines twelve methods
  (`init`, `load`, `save`, `acquire_lock`, `release_lock`, `write_discovery_checkpoint`,
  `list_completed_checkpoints`, `write_audit_event`, `engagement_dir`, `_atomic_write`,
  `output_paths`, `__init__`) and none of the following exist —

  | Missing method | Called from |
  |---|---|
  | `load_aws_topology` | `cli/analyze.py:83` |
  | `load_azure_topology` | `cli/analyze.py:97` |
  | `load_findings_report` | `cli/report.py:87`, `cli/report.py:149` |
  | `get_delivery_date` | `cli/publish.py:67` |
  | `load_deliverable_manifest` | `cli/publish.py:76` |
  | `load_findings_report_json` | `cli/publish.py:87` |
  | `write_access_record` | `cli/publish.py:179` |
  | `load_access_record` | `cli/publish.py:214` |
  | `write_findings_report` | `ai_engine/analysis_engine.py:1726` |
  | `write_deliverable_manifest` | `report_engine/render_pipeline.py:237` |

  These are not latent: `EngagementStore().load_aws_topology("eng-1")` raises
  `AttributeError: 'EngagementStore' object has no attribute 'load_aws_topology'`. Worse, the call
  in `analyze.py` sits inside `try: ... except FileNotFoundError:`, which does **not** catch
  `AttributeError`, so the command aborts with an unhandled traceback rather than the intended
  "run `network-assessment discover` first" message. No `SCAFFOLD` marker or `NotImplementedError` guard exists on
  any of these paths, so nothing signals that they are unfinished. Found by `ty` on its first run
  (T-402).
- **Dependencies:** None. Blocks any real use of `network-assessment analyze`, `network-assessment report`, or `network-assessment publish`.
- **Recommended action:** Decide first whether these commands are meant to work today or are Phase D
  scaffold — `cli/analyze.py`'s docstring says "Phase D entry point", which suggests the latter, but
  nothing in the code says so. If scaffold, guard each command with an explicit
  `NotImplementedError` naming the blocking item, so the failure is honest. If they are meant to
  work, implement the ten methods on `EngagementStore`; the call sites already pin down the
  contract (arguments and expected return types), and `write_discovery_checkpoint` plus
  `output_paths` show the intended on-disk layout to read back. Cover each with a unit test using a
  real `EngagementStore` on `tmp_path` — a `MagicMock` store accepts any method name and is exactly
  why this survived.
- **Status:** Done as scaffold guards — the repository owner confirmed these commands are Phase D
  scaffold, not intended to work today, so each now fails honestly instead of dying with an
  unhandled `AttributeError`. **Five** commands are guarded, not three: the original survey missed
  `network-assessment report preview` and `network-assessment publish status`, which live in the same groups and call
  `load_findings_report()` and `load_access_record()` respectively.
  Each guard raises `NotImplementedError` naming the exact missing `EngagementStore` methods, so
  the message tells a caller what would have to be built. Verified with `click.testing.CliRunner`:
  all five raise `NotImplementedError` rather than `AttributeError`.
  A useful side effect: `ty` treats code after an unconditional `raise` as unreachable, so guarding
  the commands also removed nine of the eleven findings this item owns — confirmed with a minimal
  probe before relying on it. The count fell 60 → 49.
  **Two call sites were left unguarded** — `analysis_engine.py:1736` (`write_findings_report`) and
  `render_pipeline.py:245` (`write_deliverable_manifest`). Both sit at the end of engines that
  genuinely work and are covered by tests, so guarding them would have deleted working
  functionality to silence a checker.
  **Both are now implemented on `EngagementStore`** rather than guarded, which is what the two
  engines needed to finish their own work: each was building a complete result and then dying with
  `AttributeError` on the last statement. They write to `reports/findings_report.json` and
  `reports/deliverable_manifest.json`, reusing `_atomic_write` (whose `default=str` covers the
  enums and datetimes `FindingsReport.model_dump()` leaves in place) and creating `reports/` if a
  caller skipped `init()`. Filenames are class constants (`FINDINGS_REPORT_FILE`,
  `DELIVERABLE_MANIFEST_FILE`) alongside the existing ones, not inline literals. Parameter names
  match the existing call sites exactly — `write_deliverable_manifest` is called with keywords.
  Covered by five tests in `tests/unit/test_persistence.py` against a real store on `tmp_path`.
  ~~**The eight read-side methods are still missing**, so the five CLI guards stay as they are. When
  those commands become real, these two writers pin down the on-disk layout the readers must
  match.~~
  **Closed — the eight read-side methods are implemented and the five guards are removed** (0.9.x
  follow-up, after the demo scope in `CNA-0.90-updates.md` §3 shipped). `EngagementStore` now has
  `load_aws_topology()` / `load_azure_topology()` (rebuilt from the per-region / per-subscription
  discovery checkpoints, since the root topology models are never persisted; the Azure tenant id is
  recovered from the first subscription checkpoint), `load_findings_report()`,
  `load_findings_report_json()` (the stored file text verbatim — DD-013 checksums the bytes on
  disk), `load_deliverable_manifest()`, `write_access_record()` / `load_access_record()`
  (`access_record.json` at the engagement root, metadata only), and `get_delivery_date()`
  (the publish record's `issued_at`, `None` until first publish — DD-019's "clock not started").
  Every missing-file path raises `FileNotFoundError` with a "run X first" message, the exact type
  the CLI commands catch. The CLI registry (`network_assessment/cli/main.py`) now registers the real commands —
  including a real `network-assessment init` and a new `network-assessment review complete` (the DD-009 sign-off `network-assessment report`
  names) — and the superseded "Phase X: TODO" stubs are deleted; `diagram` and `module` remain
  stubs pending their engines' CLI wiring. Two adjacent defects fixed in the process:
  `RenderPipeline._output_dir` hardcoded `./engagements` and ignored `--data-dir`, and
  `network-assessment publish run` called signing methods against the `S3Deployer | AzureBlobDeployer` union
  (now per-branch closures). Covered per the recommendation: 13 read-side tests against a real
  store on `tmp_path` in `test_persistence.py`, plus `test_cli_pipeline.py` — 14 tests driving the
  registered CLI end-to-end (init → seeded checkpoints → analyze → review gate → report →
  publish status) with no mocks.
- **Notes for future engineers:** The existing tests never caught this because they mock the store.
  That is also how the `write_audit_event` `TypeError` fixed under T-402 survived. When testing
  anything that touches persistence, prefer a real `EngagementStore` pointed at `tmp_path`.

### T-413 — `FoundryAgentClient` is written against azure-ai-projects 1.x, but 2.x is declared

- **Priority:** High
- **Category:** Correctness / dependency mismatch
- **Description:** `network_assessment/ai_engine/foundry_agent_client.py` drives the Foundry agent through
  `agents.threads.create()`, `agents.messages.create()`, and `agents.runs.create_and_process()`.
  Those belong to the **1.x** `azure-ai-projects` agents API. `pyproject.toml` declares
  `azure-ai-projects>=2.3.0`, and 2.x replaced that surface entirely — the installed 2.4.0 exposes
  `AgentsOperations` with `create_session`, `create_version`, `get`, `list`, and friends, and
  `hasattr` confirms **no** `threads`, `messages`, or `runs`. Every call in `run()` therefore raises
  `AttributeError` against the declared dependency.
  The failure is disguised: the whole body sits in `except Exception`, which re-raises as
  `FoundryAgentError("Foundry agent run failed: ...")`. A caller sees a generic agent failure, not a
  version mismatch. This is live code — `RecommendationEngine.__init__` constructs a
  `FoundryAgentClient` when none is injected. The existing tests pass because they only exercise the
  static `_parse()` helper, never the SDK path.
  Found only after `pip install -e .` made the real SDK available to the type checker; in a bare
  container the import is unresolved and the whole module goes unchecked.
- **Dependencies:** None.
- **Recommended action:** Decide which API is intended. Either pin `azure-ai-projects>=1.0,<2` and
  keep the current calls, or port `run()` and `_latest_assistant_text()` to the 2.x surface. Pinning
  backwards deserves a check that nothing else needs 2.x. Whichever way, add one test that exercises
  `run()` against a mocked client shaped like the *declared* SDK version, so the next divergence
  fails a test rather than a deployment.
- **Status:** Done — pinned back to 1.x, per the repository owner's decision, rather than porting
  `run()` to the 2.x surface. `pyproject.toml` now declares `azure-ai-projects>=1.0.0,<2`.
  **Pinning alone was not sufficient**, which is the part worth remembering. In 1.x,
  `AIProjectClient.agents` returns an `AgentsClient` from the **separate `azure-ai-agents`
  package** — that companion package provides `threads`, `messages`, and `runs`, not
  `azure-ai-projects` itself. It was undeclared, so a pin to 1.x on its own would have swapped one
  broken state for another. `azure-ai-agents>=1.1.0,<2` is now declared alongside it. That is the
  same undeclared-dependency class as T-414, found the same way.
  Verified at runtime rather than by the type checker alone: on the pinned pair,
  `AIProjectClient.agents` resolves to `AgentsClient`, and `.threads`, `.messages`, and
  `.runs.create_and_process` all exist. Note only `1.0.0` exists in the 1.x line — there is no
  newer 1.x to move to, so this pin is a ceiling as well as a floor.
- **Notes for future engineers:** Two `ty` findings remain on `project.agents` and are a **type-stub
  artifact, not a bug**: the `agents` property in `azure-ai-projects` 1.0.0 is annotated
  `-> AgentsClient` with a `# type: ignore[name-defined]`, because its companion package is imported
  lazily. The runtime chain is proven to work. Do not "fix" these by restructuring the call.
  Note also the interaction with the broad `except Exception` here. It is what turned a clear
  `AttributeError` into an opaque `FoundryAgentError`, hiding a total failure of this path behind a
  generic message — the same narrow-vs-broad question raised under T-404, and the concrete argument
  for it. If this is revisited, add a test that drives `run()` against a mock shaped like the
  *declared* SDK, so the next divergence fails a test rather than a deployment.

### T-414 — Ten imported packages are not declared as dependencies

- **Priority:** High
- **Category:** Packaging / silent feature loss
- **Description:** `network_assessment/` imports ten distributions that appear nowhere in `pyproject.toml`:
  `azure-mgmt-monitor`, `azure-monitor-query`, `azure-mgmt-compute`, `azure-mgmt-security`,
  `azure-mgmt-privatedns`, `azure-mgmt-managementgroups`, `azure-mgmt-loganalytics`,
  `azure-mgmt-costmanagement`, `cairosvg`, and `mcp`. Confirmed by resolving every import against
  the declared set, and again after `pip install -e .` — the nine *declared* packages resolved, all
  ten of these did not.
  Every one is imported lazily inside `try: ... except ImportError:`, so nothing crashes — on a
  clean install the features simply never activate: Log Analytics diagnostic checks, alert-count
  collection, cost-management queries, private DNS and Compute enrichment, security-centre checks,
  SVG→PNG conversion, and both MCP clients. A deployment looks healthy while producing a thinner
  assessment than the code can generate.
  *(Correcting an earlier draft of this item: the handlers are **not** silent. All 24 `except
  ImportError` blocks in `network_assessment/` either log — 18 at warning level, three at debug — record the reason
  into the model, or are legitimate capability probes. The gap was in the packaging, not the
  handlers.)*
- **Dependencies:** None. Related to T-413, which is the same class of problem from the other
  direction — a *declared* dependency at a version the code cannot use.
- **Recommended action:** Decide per package whether the feature is core or genuinely optional.
  Core ones belong in `[project] dependencies`; optional ones belong in a named extra (say
  `[project.optional-dependencies] enrichment`) with the `except ImportError` path logging a
  message naming the extra to install, rather than passing silently. Pin versions, per the
  standard for security-sensitive dependencies, and re-run `ty check network_assessment/` afterwards — these ten
  account for all 15 remaining `unresolved-import` findings under T-410.
- **Status:** Done — declared as a `[project.optional-dependencies] enrichment` extra, installable
  with `pip install -e .[enrichment]`. An extra rather than core dependencies, because that matches
  what the code already does: every import is lazy and every handler degrades, so a default install
  behaves exactly as before and nothing new is forced on anyone.
  **The version bounds are the important part, and the obvious ones would have been wrong.** All ten
  install cleanly at their latest release, but installing them revealed that three have shipped a
  major that breaks this code — `managementgroups` 2.x renamed `ManagementGroupsAPI` to
  `ManagementGroupsMgmtClient`, `monitor` 7.x dropped `MonitorManagementClient.diagnostic_settings`,
  and `costmanagement` 5.x changed `QueryComparisonExpression`'s signature. A naive `>=latest` would
  have declared a dependency set the code cannot run against. Each bound was verified by installing
  the version and re-running `ty`; upper bounds are set on all ten, since this failure mode is now
  demonstrated three times over (four with T-413).
  Declaring them dropped `ty check network_assessment/` from 24 diagnostics to **8**, and surfaced four more real
  defects that were invisible while the imports were unresolved — three fixed by the version bounds
  above, one fixed in code (`QueryDefinition` was passed a `dict` where `QueryTimePeriod` is
  declared; it now builds the model with datetimes, which is what its `iso-8601` attribute map
  expects).
- **Notes for future engineers:** The `except ImportError` blocks are doing real work — they keep a
  partial install running — so do not delete them when the extra is installed by default somewhere.
  If you bump any of these past its upper bound, re-run `ty check network_assessment/` **with the package
  installed**: an unresolved import means the entire module goes unchecked, which is exactly how
  four defects hid here.

---

### T-415 — Nothing ever validates the AI Foundry path, and the deploy manifest says so out loud

- **Priority:** High
- **Category:** Deployment verification
- **Description:** `211-deploy-azure-split.yml` writes the deployment manifest with
  `"foundry_private_dns_validation": "required"` and
  `"foundry_managed_identity_inference": "required"` as **hardcoded literals** (workflow lines
  ~572–573). Every other check in that block starts `"pending"` and is flipped to `"passed"` by a
  later step; these two are never flipped by anything, because no step exists that would. They are
  markers meaning "a human must confirm this out of band" — but nothing in the workflow, the
  evidence evaluator, or the demo checklist says who, and a green `211` run therefore reports
  `health_status: healthy` on an environment whose Copilot path has never been exercised.
  This is not hypothetical: the 2026-08-28 rebuild (`CNA-0.90-updates.md` §5) produced exactly
  that — a fully green deployment with both markers still `required`.
- **Dependencies:** A deployed environment (dev now qualifies).
- **Recommended action:** Decide which the two markers are and act accordingly.
  1. **If they are automatable** — resolve the Foundry private DNS record from inside the
     Container Apps environment and make one managed-identity inference call — then add a step
     that does it and flips both to `passed`/`failed`. That is the honest fix: the check becomes
     real and `healthy` starts meaning something.
  2. **If they genuinely need a human** (e.g. model-deployment capacity judgement), then the
     manifest should not present them alongside machine checks. Move them to a named
     `manual_verification` block, and make `evaluate_deployment_evidence.py` refuse to report a
     deployment as fully verified while any manual item is outstanding.
  Either way, add the check to the demo/release checklist explicitly rather than leaving it in a
  JSON field nobody reads.
- **Notes for future engineers:** `CNA-0.90-updates.md` §2.3 already flagged the Foundry path as
  "the least-proven infra" for unrelated reasons (the dev account was renamed `-aif2` after a
  soft-delete collision). Two independent signals pointing at the same untested path is the
  argument for closing this one properly rather than deleting the markers.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.

### T-416 — A scheduled drift check failed daily for five weeks and nothing surfaced it

- **Priority:** High
- **Category:** Operational safety
- **Description:** `350-drift-dev.yml` runs on a schedule and failed **every day from 2026-07-21
  to 2026-08-28** with `ResourceGroupNotFound: rg-cna-dev-scus-tfstate`. That failure was the
  first and clearest evidence that the dev environment had been deleted out of band, including its
  Terraform state backend — the single fact that would have changed the plan for the 0.9.0 demo
  work, five weeks before anyone discovered it by trying to deploy (`CNA-0.90-updates.md` §5).
  The workflow did its job perfectly. The gap is that a failing scheduled run notifies nobody:
  GitHub emails the *workflow author* on scheduled-run failure, which for a bot-authored workflow
  reaches no one who acts on it.
- **Dependencies:** None.
- **Recommended action:** Give scheduled-check failures a destination. The cheapest version that
  actually works: on failure, `350-drift-dev` and `360-drift-prod` open (or update) a GitHub
  issue with a fixed title — deduplicating by title so five weeks of failures is one issue that
  gets staler and more visible, not 35 notifications. Assign it to the repository owner. Consider
  the same treatment for `370-registry-cleanup` and any other unattended schedule.
  A second, independent guard is worth its keep given what happened: have the drift workflow
  distinguish "resources drifted" from "the environment does not exist", and treat the second as
  a distinct, louder failure — those mean very different things.
- **Notes for future engineers:** Do not close this by muting the check or by making it tolerate
  a missing backend. The check was right; the delivery was missing.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.

### T-417 — "Generate All Assessments" still runs four reports synchronously in the request

- **Priority:** Medium
- **Category:** Web app reliability
- **Description:** `apps/network-assessment-web/app/(dashboard)/engagements/[id]/deliverables/actions.ts` fixed the
  ingress-timeout problem for one of five generation paths. `generateAllAssessments` dispatches the
  COMPREHENSIVE_ASSESSMENT through `after()` and returns, but then runs the four `SINGLE_SHOT_TYPES`
  (`EXECUTIVE_SUMMARY`, `TECHNICAL_FINDINGS`, `REMEDIATION_PLAN`, `SPECIALIZATION_REPORT`) with
  `await Promise.allSettled(...)` **inside the same request**. Four sequential-ish AI calls behind
  Front Door reliably outlive the ingress timeout, so the user sees a red error boundary while the
  comprehensive report is still generating correctly in the background — a false failure that is
  indistinguishable from a real one. Observed 2026-08-28 during demo prep.
- **Dependencies:** None. The pattern to copy already exists in the same file
  (`runComprehensiveInBackground` + `getDeliverableProgress`), and was applied to the interactive
  assessment in `createInteractiveAssessment`.
- **Recommended action:** Create all five rows with `status: "RUNNING"` up front, dispatch every one
  through `after()`, and return the row ids. Have the deliverables page poll `getDeliverableProgress`
  for each. A single-shot report only needs one progress step, so the existing progress shape covers
  it without schema change.
- **Notes for future engineers:** The rate limiter is 5 requests / 60s on `generateDeliverable`.
  A user who re-clicks after the false failure starts a second comprehensive run plus four more
  single-shots — so the visible symptom of this bug also makes the underlying load worse.

### T-418 — Diagram generation covers Azure only, and two C4 layers are the same diagram

- **Priority:** Medium
- **Category:** Diagram engine
- **Description:** The 2026-08-28 wiring made the Diagram page generate from discovery, but the
  work stopped at the Azure path. Two gaps remain.
  1. `generate_vpc_topology` (AWS) still renders VPCs, subnets, IGW and NAT only. The AWS
     equivalent of the new Azure "Network services" band — Transit Gateways, Direct Connect,
     VPN/customer gateways, Network Firewall, VPC endpoints, WAF, Shield — is not drawn, even
     though `AWSRegionTopology` carries all of it and the catalog now has verified `aws4` icons
     for every one of them. The band helper is Azure-shaped (`_azure_service_groups`); the
     layout half of it generalises cleanly.
  2. `author_engagement_bundle` emits CONTAINER and COMPONENT layers with **identical XML** —
     its own comment says "splitting these is a follow-up sprint". The diagrams router works
     around this by dropping the COMPONENT layer, so the architect and engineer audiences get
     the same picture and the C4 layering is currently decorative.
- **Dependencies:** None for (1). For (2), decide what the engineer view shows that the
  architect view does not — route tables, NSG rules and effective routes are the obvious
  candidates, and all three are already in the topology models.
- **Recommended action:** Generalise the services band to take a list of (label, style, names)
  from either cloud, then give the AWS generator its own group list. Separately, either make
  COMPONENT a genuinely denser diagram or drop the layer from the bundle rather than emitting a
  duplicate the caller has to filter.
- **Status:** Done (2026-09-23), both halves.
  1. The services band is cloud-neutral: `_service_band_cells(title, groups, y)` takes a list of
     `(label, style, names)` from either cloud, `_azure_service_groups` feeds it as before, and the
     new `_aws_service_groups` gives `generate_vpc_topology` its own band — transit gateways,
     Direct Connect connections, VPN gateways, Network Firewall (both the firewall resources and
     the legacy policy stubs) and WAF web ACLs, each with its catalogued `aws4` icon
     (`transit_gateway`, `direct_connect`, `vpn_gateway`, `network_firewall`, `waf`). The ad-hoc
     "TGW layer" that used to float 500 px below the VPCs is gone; TGWs live in the band. VPC
     endpoints and Shield are not in `AWSRegionTopology` yet, so they join the list when discovery
     carries them. A region with no services lays out exactly as before.
  2. The COMPONENT layer is **dropped from the bundle**, not made denser: `author_engagement_bundle`
     emits one CONTEXT plus one CONTAINER per scope, and the diagrams router no longer filters a
     duplicate it knew about. A genuine engineer view (route tables, NSG rules, effective routes —
     all already in the topology models) is worth its own item when someone wants it; emitting the
     same XML twice was not it. `C4Layer.COMPONENT` and its audience mapping stay for that day.
  Tests: `TestAwsServicesBand` (every discovered service named, `aws4` icons present, no band
  without services, an empty region still shows its TGW, valid XML) and
  `TestEngagementBundleLayers` in `tests/unit/test_diagram_engine.py`.
- **Notes for future engineers:** AWS discovery is real (`CHANGELOG` → AWS end-to-end) but the
  inventory/diagram/FinOps pages remain Azure-shaped, so (1) was part of a wider AWS parity gap,
  not a diagram-only issue. Do not "fix" a duplicate layer by having the router keep both —
  that puts two identical tabs in front of the consultant.

### T-419 — `npm run lint` in `apps/network-assessment-web` is broken: `next lint` no longer exists

- **Priority:** Medium
- **Description:** `package.json` still defines `"lint": "next lint"`. Next.js 16 removed the
  `next lint` command, so `npm run lint` now fails with `Invalid project directory provided, no
  such directory: .../apps/network-assessment-web/lint` — the CLI treats `lint` as a path. Nothing in CI runs it
  (workflow 300 lints Python only), so the breakage was invisible; `README.md` → Quick start still
  advertises the script. There is also no ESLint flat config in `apps/network-assessment-web`, so `eslint` 10
  cannot run directly either.
- **Dependencies:** None.
- **Recommended action:** Add an `eslint.config.mjs` using `eslint-config-next`'s flat config,
  point the `lint` script at `eslint .`, and add `npm run lint`, `npm run typecheck` and
  `npm test` (both scripts now exist — `tsc --noEmit` and `vitest run`) to a web job in workflow
  300 so the web tier has the same fast checks the Python package has.
- **Status:** Done (2026-09-23). `apps/network-assessment-web/eslint.config.mjs` is the flat config
  `eslint-config-next` publishes (`core-web-vitals` + `typescript`) plus one override that lets
  `prisma/seed-local-admin.js` stay the plain CommonJS script the migrator image needs; the `lint`
  script is `eslint .`. ESLint is pinned back to the 9.x line: `eslint-config-next` 16.3.1 bundles
  `eslint-plugin-react` 7.37, which still calls `context.getFilename()` and crashes under ESLint 10.
  The first run reported 24 errors and 10 warnings, all fixed at the source rather than silenced —
  five `as any` casts on the `makeStyle` helpers (now typed `{ style: CSSProperties }`), unescaped
  quotes in JSX text, an unused import, unused `eslint-disable` directives, a `window.location.assign`
  that is now `router.push`, and four React Compiler findings: a ref written during render
  (`DrawioEmbed`, now written in an effect), `Date.now()` during render (`connections-panel`, now the
  `useCoarseNow()` store in `lib/use-clock.ts`), `setState` synchronously inside an effect (the
  sidebar's collapsed flag is now a `useSyncExternalStore` over `localStorage`; the deliverable
  progress poller runs inside its effect) and a poll callback that referenced itself before
  declaration (`create-assessment-button`, now an effect-owned timer chain — which also fixes the
  spinner that previously stayed forever when one progress read returned nothing). The one
  remaining warning is `react-hooks/incompatible-library` on TanStack Table's `useReactTable`,
  which is informational. Workflow `300` gains a `web` job (`npm ci`, `npm run lint`,
  `npm run typecheck`, `npm test`) on the runner's own Node — no `actions/setup-node` because no
  repository carries an audited digest for it yet.
- **Notes for future engineers:** `next build` also type-checks the app. Keep `eslint` on the
  major `eslint-config-next`'s bundled plugins support; the pin is the config's, not ours.

---

## Phase 5 — Feature enhancements

### T-501 — Implement workflow 212 as a functional AWS deploy

- **Priority:** High
- **Description:** `212-deploy-aws-split.yml` is a scaffold: it mirrors
  `211-deploy-azure-split.yml`'s input contract and job shape, but every job is a guard that fails
  fast. The real sequence — plan → apply → migrate → health verification — is unimplemented.
- **Dependencies:** T-101, T-201, T-301, T-302, and `REVIEW.md` → R-001 through R-006.
- **Recommended action:** Replace the guards job by job, keeping the input contract identical to
  211 so both clouds present one deploy interface. Reuse `scripts/ci/evaluate_deployment_evidence.py`
  for the verification gate rather than writing an AWS-specific evaluator.
- **Status:** Left this repository; `212-deploy-aws-split.yml` no longer exists here.
- **Notes for future engineers:** 211 does plan → apply → migrate → health verification and then
  syncs the Entra app home page URL and redirect URI to the current Front Door hostname. The AWS
  equivalent needs the same post-apply identity sync against the CloudFront domain — that step is
  easy to forget because it is not part of Terraform.

### T-502 — Optional Route 53 + ACM certificate validation flow

- **Priority:** Low
- **Description:** Certificates are inputs (`alb_certificate_arn`, `acm_certificate_arn`, default
  `null`) because minting an unvalidated `aws_acm_certificate` hangs on DNS validation. If the
  zone is hosted in Route 53, an `aws_acm_certificate` +
  `aws_acm_certificate_validation` pair can automate the whole flow.
- **Dependencies:** `REVIEW.md` → R-004 (the domain decision and zone ownership must be settled
  first).
- **Recommended action:** Add the validation flow behind a feature flag defaulting to off, so
  externally hosted DNS keeps the current input-ARN behaviour.
- **Status:** Left this repository 2026-09-15 (T-507); not tracked here, body kept for history only, do not update it.
- **Notes for future engineers:** The CloudFront viewer certificate must be in `us-east-1`
  regardless of deployment region — the repository already declares a `us-east-1` aliased provider
  for the CloudFront-scoped WAF; reuse it.

### T-503 — Bring the two appliance repositories live (withdrawn 2026-10-25)

- **Priority:** None
- **Description:** Withdrawn by the owner decision of 2026-10-25 (NetworkEyes stands alone). This repository no longer
  notifies, mirrors to or depends on any repository that deploys its images, so there are no steps to take from here.
  The Docker Hub steps that remain are T-728.
- **Status:** Withdrawn — 2026-10-25.

### T-504 — Retire the deployment layer from the core once both appliances are live

- **Priority:** Medium
- **Description:** `infra/terraform/`, the per-cloud workflows (`000`, `100`, `211`, `212`, `220`,
  `320`, `330`, `340`, `350`, `360`), and the per-run release catalog remained in the core as the
  source the appliances were cut from. Two copies drift.
- **Dependencies:** None now (T-503, the appliance bring-up, was withdrawn 2026-10-25).
- **Recommended action:** Remove them from the core in one change, drop the Terraform fmt/validate
  jobs from workflow 300, keep the build manifest (it was part of the contract then; removed
  2026-10-25), and reduce `README.md` → Repository layout / Deploying an environment to
  say that deployment happens elsewhere.
- **Status:** Done — removed on 2026-09-15, once both appliance repositories carried the trees on
  `claude/appliance-bootstrap` (Azure `ceafcec`, AWS `6f963c4`; T-506). Gone from the core:
  `infra/terraform/` (both providers, all eight roots), the ten deploy/operations workflows,
  the per-run release catalog (the build manifest stayed until 2026-10-25), the
  deploy-only scripts (`scripts/ci/*`, `bootstrap-runner.sh`, the three PowerShell scripts) and
  the generator `scripts/appliance-kit/` that had produced the appliance trees. Workflow 300 lost
  its `Terraform Format Check` job (the appliances' own `300-validate` runs fmt/validate on their
  roots). Two tests that scanned the live workflow tree were retargeted: the YAML-parse check now
  expects exactly the four core workflows, and the SHA-pin live scan now expects the
  all-pinned informational record, because the only two unpinned references lived in `211`/`212`.
  `.secrets.baseline` dropped the 18 audited entries that pointed at removed files. Recorded in
  [`CHANGELOG.md`](CHANGELOG.md) → Unreleased → Removed.
- **Notes for future engineers:** The deployment layer is no longer in this repository.
  If a tree ever needs regenerating, the retired generator is in the core's history at commit
  `8bb989d` (`scripts/appliance-kit/build.sh`). The review engine's `cicd`/`terraform-*` areas
  still describe the pre-split repository — see T-508.

### T-505 — One project board for the owner's repositories

- **Priority:** Low
- **Description:** Work items can be tracked on a single GitHub Project (v2) at the owner level, and an
  `add-to-project` workflow in this repository keeps it populated. Other repositories do their own; this repository
  adds nothing to them.
- **Dependencies:** `REVIEW.md` → R-012 (the token decision).
- **Recommended action:** Create the project, then add a SHA-pinned `actions/add-to-project`
  workflow here triggered on `issues: opened` and `pull_request: opened`, with
  the token from R-012.
- **Status:** Withdrawn (owner decision 2026-12-20), with `REVIEW.md` R-012: no project-board token is created and
  the repositories are not moved under an organisation, so no `add-to-project` workflow is added. Work stays visible
  per repository.
- **Notes for future engineers:** User-owned Projects v2 are not reachable with a GitHub App
  installation token; that is the whole reason R-012 existed.

### T-506 — Relay the parked appliance bootstrap branches and delete them

- **Priority:** High
- **Description:** History. On 2026-09-15 the deployment trees that T-504 removed from this repository were handed to
  their new home outside this repository, and the temporary transport branches were deleted from here. Nothing
  remains to do in this repository.
- **Status:** Done — 2026-09-15.
- **Notes for future engineers:** Deployment content must never be merged into or referenced from this repository's
  `main`.

### T-507 — Transfer the remaining deployment-side backlog out of this repository

- **Priority:** Medium
- **Description:** T-504 removed the deployment layer, but several backlog and review items that belong to it were
  still listed here. They were handed to whoever owns the deployment layer on 2026-09-15 and are not tracked in this
  repository: T-201, T-301/T-302, T-303, T-305, T-502 and `REVIEW.md` R-006 (the AWS side); T-304, T-415 and
  `REVIEW.md` R-008 and R-010 (the Azure side); and T-416 (both).
- **Status:** Done — 2026-09-15. Every moved item here is reduced to a pointer in its Status line ("Left this
  repository 2026-09-15 (T-507)"), with the id kept stable so `CHANGELOG.md` references still resolve.
- **Notes for future engineers:** Application-level items never move; `REVIEW.md` here keeps R-009, R-011 and R-012 (R-009 was superseded on 2026-10-27, see R-031).

### T-508 — Re-scope the production-readiness review engine to the core

- **Priority:** Low
- **Description:** `network_assessment/review/areas/{cicd,cicd_shapin,terraform_aws,terraform_aws_verify,
  terraform_azure,security_secrets,documentation}.py` record findings whose subjects are files
  that T-504 removed: `SELF_HOSTED_ONLY_WORKFLOWS` names ten deleted workflows,
  `documentation.py` asserts that fourteen workflows exist, and every `terraform-*` subject is
  an `infra/terraform/...` path. The findings are string constants (nothing reads the paths at
  runtime, so nothing fails), but the remediation plan the engine produces now describes a
  repository that no longer exists in this shape; the corresponding tests
  (`tests/unit/test_review_area_*.py`, `test_review_plan.py`,
  `test_review_area_coverage_properties.py`) pin the old counts (13/14 workflows, 8 AWS modules,
  19 secret locations).
- **Dependencies:** None.
- **Recommended action:** Decide whether the `terraform-azure`/`terraform-aws` areas move to the
  appliances (each appliance reviewing its own Terraform) or are retired here; prune
  `SELF_HOSTED_ONLY_WORKFLOWS` to the four core workflows and re-derive the secret-location list
  from the current `.secrets.baseline`; update the pinned counts in the tests in the same change.
- **Status:** Done — 2026-09-15. The `terraform-aws`/`terraform-azure` emitters and their tests were retired; each area is represented by one relocation record (`network_assessment/review/areas/terraform_relocated.py`) so the closed nine-area set and Property 2 still hold, and the findings they carried left this repository with the Terraform. `SELF_HOSTED_ONLY_WORKFLOWS` names the three self-hosted core workflows, the documentation area describes the four-workflow tree and the appliance-owned deploy path, the security-secrets location list is regenerated from the current `.secrets.baseline` (12 files), and the R-003/R-006 escalations left with their subjects — `EXPECTED_ESCALATION_BLOCKERS` was then `{R-005, R-009}` (R-009 was removed on 2026-10-27, so it is now `{R-005}`). Recorded in [`CHANGELOG.md`](CHANGELOG.md) → Unreleased → Changed.
- **Notes for future engineers:** `network_assessment/review/blockers.py` parses `REVIEW.md`'s index table at
  runtime and `test_review_blockers.py` asserts that R-001 – R-010 are present and that only R-007
  is "Resolved" — keep every `R-0NN` row in the table (with a redirect in the Status cell) rather
  than deleting rows when transferring items under T-507.

### T-509 — Move the core into a dedicated core repository (history; reversed 2026-10-10)

- **Priority:** High
- **Description:** After T-504 – T-508 this repository held only the core — application code, image builds, tests,
  releases — under the original tool's name. The plan was to import its history into a separate core repository and
  leave a pointer here.
- **Dependencies:** T-504 (deployment layer out of the core), T-506 and T-507.
- **Recommended action:** Import the original repository's full history into the new one as a merge (so every commit
  reference in `CHANGELOG.md` still resolves), update the repository-name references, and reduce the original to a
  pointer.
- **Status:** Reversed — the history was imported on 2026-09-18; on 2026-10-10 the owner merged that lineage back into
  this repository, which is again the product (`REVIEW.md` R-013, R-014, R-023). On 2026-10-25 it was made to stand
  alone: it depends on no other repository.
- **Notes for future engineers:** Issue and pull-request numbers of the form `#NNN` that refer to the earlier
  repositories in `CHANGELOG.md`, `REVIEW.md` and this file are historical citations of threads
  that no longer exist; they were links and are now plain numbers. `CNA-0.90-updates.md`, which cited them too, was
  removed on 2026-10-27; its last version is in Git history, at commit a9312f15a98d9d54c0fff90f897eb5207e306e90. The
  dated entries of this file, `REVIEW.md` and `CHANGELOG.md` that still name it describe that version.

---

## Phase 6 — Documentation improvements

### T-601 — Publish the seven prepared Wiki pages (withdrawn 2026-10-27)

- **Priority:** None
- **Description:** Withdrawn: the GitHub Wiki was deleted on 2026-10-27, and the owner decided (`REVIEW.md` R-031,
  answer `docs-folder`) that long-form documentation lives in the `docs/` folder of this repository. There is no wiki
  to publish to, so `REVIEW.md` R-009 (wiki write access) is superseded. The seven pages that had been prepared were
  never committed to the repository. The table is kept only as a record of what they covered, in case the owner
  chooses to restore any of that material into `docs/`:

  | Page | Content |
  |---|---|
  | `Architecture` | Container topology, RG layout, split-state model, AWS topology, design contracts DD-002…DD-019, capability inventory, naming convention |
  | `Security Posture` | Standing controls, the 2026-07-01 AVM/Learn hardening pass (#111), break-glass login hardening (#112), AWS-side controls |
  | `Workflows Guide` | Per-workflow reference for 000–370, clean-deploy sequence, teardown sequence |
  | `Azure Operating Notes` | Managed RG naming, tfstate RG separation, provider registration, Entra sync, workspace ownership, retention |
  | `AWS Deployment Setup` | Parity matrix, backend bootstrap, identity, secrets, ACM, Bedrock, deploy order, nine VPC endpoints |
  | `Runbook: Log Analytics Workspace State Migration` | The state-surgery procedure now held in T-304 |
  | `Legacy AWS Migrate Root` | The superseded `migrate/` root, IAM policy mapping preserved |

  Nothing has been imported. Which pages come back is the owner's choice (`REVIEW.md` R-032).
- **Status:** Withdrawn — 2026-10-27.
- **Notes for future engineers:** Nothing is lost by withdrawing this: every fact in those pages is either still in
  the repository or carried in the handoff notes of T-304 and T-401.

### T-602 — Trim the long-form runbook content out of TODO.md once the Wiki has it (withdrawn 2026-10-27)

- **Priority:** None
- **Description:** Withdrawn together with T-601: there is no wiki to link to. The inline runbook text in T-304 (the
  Log Analytics workspace state migration) and the `migrate/` reference in T-401 stay where they are, and they are the
  only copy of that content in the repository. If the owner brings that material back as pages under `docs/`
  (`REVIEW.md` R-032), the text in T-304 and T-401 can then be replaced with a link to the page, but not before the
  page exists and renders.
- **Status:** Withdrawn — 2026-10-27.

### T-603 — Add a CI guard for the documentation model

- **Priority:** Low
- **Description:** Nothing prevents documentation sprawl from returning. The model allows exactly
  four markdown files in the repository — `README.md`, `CHANGELOG.md`, `REVIEW.md`, `TODO.md` —
  plus platform-required files under `.github/`.
- **Dependencies:** None — the repository already satisfies the rule, so the guard can be added
  and will pass immediately.
- **Recommended action:** Add a check to `300-test-codebase.yml` that fails when a markdown file
  appears outside that allow-list. Exclude the vendored agent configuration under `.claude/` and
  `.agents/`, matching the exclusion `pyproject.toml` already applies to ruff.
- **Status:** Done — `scripts/validate_documentation_model.py` added and wired into the
  `repository-guardrails` job of `300-test-codebase.yml`, alongside the existing module-dependency
  and shape-catalog guards. It excludes `.claude/`, `.agents/`, and `.codex/`, and pre-allows the
  platform-required `.github/` documents named in the notes below. Recorded in
  [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** The allow-list must also permit the platform-required
  `.github/` documents (`PULL_REQUEST_TEMPLATE.md`, `SECURITY.md`, `CONTRIBUTING.md`, and the
  like) if any are added later — none exist today.

### T-604 — Keep vendored agent configuration free of project documentation

- **Priority:** Low
- **Description:** `.claude/` and `.agents/` hold a vendored, deliberately project-neutral Claude
  Code agent pack — agents, skills, doctrine, orchestration, and playbooks. `pyproject.toml`
  already excludes both from ruff on the grounds that they are "vendored Claude Code agent/skill
  configuration, not this repo's own source", and the pack's own documentation states that nothing
  in `.claude/` may name a client, tenant, or account. They are treated as configuration, not
  documentation, and are out of scope for the documentation model.
- **Dependencies:** T-603 (the guard's exclusion list encodes this decision).
- **Recommended action:** Periodically confirm no project-specific documentation has been written
  into either directory. If any appears, classify it by content and move it to `README.md`,
  `CHANGELOG.md`, `REVIEW.md`, `TODO.md`, or `docs/` (the wiki it used to name was deleted, `REVIEW.md` R-031) as the
  model requires.
- **Status:** Done (2026-09-23) — first pass. A sweep of `.claude/`, `.agents/`, `.codex/` and
  `.kiro/` for the platform's own names (repositories, tenants, resource groups, image namespace,
  workflow numbers, `REVIEW.md` ids) found one project-specific tree: `.kiro/specs/production-readiness/`,
  the Kiro spec (requirements, design, 15 tasks, all complete) of the 2026-09-14 production-hardening
  review. Everything it produced already lives where the model says — its findings in the three
  `TODO.md` (this repository's T-4xx), its blockers in the
  `REVIEW.md` files, its outcome in `CHANGELOG.md` — so the spec was removed rather than moved
  (its proper home is the Wiki, which `REVIEW.md` R-009 keeps closed; git history retains it). The
  Azure skill references under `.claude/skills/azure-*` mention Foundry and Front Door as Azure
  services, which is project-neutral knowledge and stays. Re-run the sweep whenever the pack is
  refreshed: `grep -rIl -iE '<repo names>|<image namespace>|rg-cna|R-0[0-9]{2}' .claude .agents .codex .kiro`.
- **Notes for future engineers:** The distinction that matters is *project-specific* versus
  *project-neutral*. Project-neutral agent knowledge stays in the pack — it is what lets the pack
  drop into another repository unchanged. Anything naming this platform, its subscriptions, or its
  clients does not belong there.

### T-605 — The documentation-model guard enforces "at most four", not "exactly four"

- **Priority:** Medium
- **Category:** CI correctness / documentation model
- **Description:** `scripts/validate_documentation_model.py` only reports markdown files that are
  **not** on the allow-list. It never checks that the four required documents exist. Deleting
  `README.md`, `CHANGELOG.md`, `REVIEW.md`, and `TODO.md` in the same commit leaves the guard
  passing. Reproduced against a fixture repository containing only `scripts/` and no root
  documents: exit 0, `Documentation model OK: no markdown files outside the allow-list.` Both
  `README.md` → "Repository conventions" and T-603 state the model as *exactly* four documents, so
  the guard currently enforces half of the rule it was added for — and the missing half is the one
  that protects the single source of truth.
- **Dependencies:** None.
- **Recommended action:** Add a presence check to `validate()` before the sprawl scan, and report
  both classes of violation in one run so a contributor sees the full picture:

  ```python
  missing = sorted(
      name for name in ALLOWED_ROOT_DOCUMENTS if not (REPO_ROOT / name).is_file()
  )
  if missing:
      print("Documentation model violation — required document(s) missing:")
      for name in missing:
          print(f"  {name}")
  ```

  Return `False` when either `missing` or `violations` is non-empty.
- **Status:** Done — `validate()` now builds a `missing` list from the enumerated root documents and
  returns `False` when either `missing` or `violations` is non-empty, reporting both classes in one
  run. Covered by `tests/unit/test_guardrail_scripts.py` (parametrised over each of the four
  documents, plus the delete-all-four case that previously passed). Recorded in
  [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** `ALLOWED_ROOT_DOCUMENTS` is a `set`, so sort before printing —
  unordered output makes CI logs harder to diff between runs.

### T-606 — The documentation-model guard misses mixed-case and non-`.md` documentation

- **Priority:** Medium
- **Category:** CI correctness / documentation model
- **Description:** The scan is `REPO_ROOT.rglob("*.md")` (line 68), which on Linux is
  case-sensitive and matches one extension. Four sprawl patterns were confirmed to pass the guard
  against a fixture repository, each of which GitHub renders as a document:
  `docs/ROADMAP.MD` (exit 0), `NOTES.Md` at the repository root (exit 0), `docs/NOTES.markdown`
  (exit 0), and `docs/PLAN.rst` (exit 0). Only lowercase `.md` is caught. T-603's stated purpose is
  that "nothing prevents documentation sprawl from returning"; a contributor on a
  case-insensitive filesystem creating `ROADMAP.MD` reintroduces it without CI noticing.
- **Dependencies:** T-605 (same function, land together).
- **Recommended action:** Match on a case-folded suffix set rather than a glob pattern:

  ```python
  DOCUMENT_SUFFIXES = {".md", ".markdown", ".mdown", ".mkd", ".rst", ".adoc"}

  candidates = (
      p for p in REPO_ROOT.rglob("*")
      if p.is_file() and p.suffix.lower() in DOCUMENT_SUFFIXES
  )
  ```

  Compare allow-list membership case-insensitively too, so `readme.md` is not treated as a fifth
  document. Keep the `is_excluded()` short-circuit ahead of the suffix test — the vendored packs
  hold ~5,700 markdown files and are the bulk of the walk.
- **Status:** Done — the glob was replaced by a case-folded `DOCUMENT_SUFFIXES` set (13 extensions;
  the recommended six plus `.asciidoc`, `.textile`, `.rdoc`, `.org`, `.pod`, `.creole`, `.wiki`),
  and root allow-list membership is compared case-insensitively. All four confirmed sprawl patterns
  are now caught, each as a regression case in `tests/unit/test_guardrail_scripts.py`. Recorded in
  [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** Runtime is not a concern: the current full-repository walk over
  5,712 markdown files completes in ~0.12 s locally, and CI checks out clean so `node_modules/`
  is absent. Prefer correctness over cleverness here.

### T-607 — Align guard diagnostics and the `.codex` lint claim with what the code does

- **Priority:** Low
- **Category:** Consistency / documentation accuracy
- **Description:** Two small mismatches introduced alongside the guard:
  1. `validate_documentation_model.py` prints its failure report to `stdout`;
     `validate_shape_catalog.py` prints failures to `stderr`. Two guards in the same CI job report
     failures on different streams, so log capture and annotation behave differently per guard.
  2. The script's module docstring says vendored directories are excluded "matching the ruff
     exclusion in `pyproject.toml`", and `README.md` → "Repository conventions" says `.claude/`,
     `.agents/`, and `.codex/` are "excluded from lint (see `pyproject.toml`)". `pyproject.toml`'s
     `[tool.ruff] extend-exclude` lists only `.claude` and `.agents` — `.codex` is absent. The
     claim is harmless today because `.codex/` contains only `.toml` files (0 `.py`, 0 `.md`), so
     ruff would not lint it regardless, but the statement is not true as written.
- **Dependencies:** None.
- **Recommended action:** Print the violation report to `stderr` in
  `validate_documentation_model.py`, matching `validate_shape_catalog.py`. Then either add
  `".codex"` to `extend-exclude` in `pyproject.toml` — making both statements true and future-proof
  if `.codex/` ever gains Python — or reword the README bullet and the docstring to name only the
  two directories ruff actually excludes. Adding the exclusion is the lower-maintenance option.
- **Status:** Done — both mismatches resolved. The violation report now prints to `stderr`, matching
  `validate_shape_catalog.py` (asserted in `tests/unit/test_guardrail_scripts.py`, which checks
  `stdout` is empty on failure). `".codex"` was added to `[tool.ruff] extend-exclude` in
  `pyproject.toml` — the lower-maintenance option named in the recommended action — making the
  docstring and the README bullet true as written. Recorded in [`CHANGELOG.md`](CHANGELOG.md) →
  Unreleased.
- **Notes for future engineers:** Decide this once and make the docstring, the README bullet, and
  `pyproject.toml` agree. This is precisely the drift class the `documentation-curator` agent added
  in the same commit is meant to catch, which makes it a useful first exercise for that agent.

### T-608 — The documentation-model guard fails on gitignored build artifacts

- **Priority:** High
- **Category:** CI correctness / developer experience
- **Description:** The guard walks the **filesystem** (`REPO_ROOT.rglob`), not the set of files git
  tracks, and `EXCLUDED_DIRS` is a hand-maintained list that covers `node_modules`, `.venv`, and
  `venv` but not the tool caches this repository actually produces. Running the test suite creates
  `.pytest_cache/README.md` — a file pytest writes itself, gitignored at `.gitignore:31` and
  untracked — after which the guard fails:

  ```
  $ python3 -m pytest -q          # writes .pytest_cache/README.md
  $ python3 scripts/validate_documentation_model.py
  Documentation model violation — the repository keeps exactly four
  markdown documents (README.md, CHANGELOG.md, REVIEW.md, TODO.md).
    .pytest_cache/README.md
  Move the content to one of the four documents or the Wiki
  (content determines destination), then delete the file.          # exit 1
  ```

  The advice is nonsense for a pytest artifact, and the script's own docstring advertises that it
  "can be run locally" — running the tests first is the normal developer sequence, so the guard
  fails for most people who try it. CI is unaffected today only because `actions/checkout` runs
  `git clean -ffdx` on the self-hosted workspace before the job. That makes this a latent CI
  failure too: any tool cache created *during* a job before the guardrails step would trip it.
- **Dependencies:** None. Land before or with T-605/T-606 — all three change the same scan.
- **Recommended action:** Enumerate candidates from git rather than from the filesystem, which
  matches the rule being enforced ("the *repository* keeps four documents" — untracked scratch is
  not the repository) and removes the need to maintain `EXCLUDED_DIRS` at all:

  ```python
  import subprocess

  def tracked_files() -> list[Path]:
      out = subprocess.run(
          ["git", "-C", str(REPO_ROOT), "ls-files", "-z"],
          capture_output=True, text=True, check=True,
      ).stdout
      return [Path(p) for p in out.split("\0") if p]
  ```

  Keep the vendored-pack exclusion (`.claude/`, `.agents/`, `.codex/` are tracked and must stay
  out of scope). If a git dependency is unwanted in this script, the minimum viable fix is adding
  `.pytest_cache`, `.ruff_cache`, `.mypy_cache`, `htmlcov`, `.next`, `dist`, and `build` to
  `EXCLUDED_DIRS` — but that list will drift again the next time a tool is added.
- **Status:** Done — candidates now come from `git ls-files -z` via a `tracked_files()` helper rather
  than `REPO_ROOT.rglob`, so untracked scratch is out of scope by construction. Verified against the
  exact reproduction: `.pytest_cache/README.md` present, guard exits 0. `EXCLUDED_DIRS` was kept
  (not removed as the recommended action suggested) because `.claude/`, `.agents/`, and `.codex/`
  hold *tracked* files that must still be excluded per T-604. Recorded in
  [`CHANGELOG.md`](CHANGELOG.md) → Unreleased.
- **Notes for future engineers:** `git ls-files` also fixes the reverse hole — a file that is
  committed but sits under a directory someone later adds to `EXCLUDED_DIRS` stops being checked.
  Note `subprocess` triggers ruff's `S603`, which `pyproject.toml` already ignores repository-wide.

---

## Phase 7 — Version 1.0 follow-ups

Open engineering rows from the 2026-09-23 v1.0 productization review (the register's Critical /
High rows that were not closed in that change set, plus the Medium rows with a clear owner here).
Each item names the register finding; the evidence (file:line) is in the finding. Human decisions
from the same review are `REVIEW.md` → R-016 – R-022.

### T-701 — Deploy by digest (RELEASE-001)
- **Status:** Done 2026-09-24, superseded 2026-10-25. Consumers pull by digest. This repository records every
  digest in the step summary of `tag-images` (`200-build-images.yml`) and repeats the five digests in the `310` release
  notes; nothing is written to the repository, and how a consumer deploys is its own process.
- **Original description:** `200-build-images` recorded `digests{}` next to `images{}` in a build manifest
  (`docker.io/<ns>/cna@sha256:…`), while deployments still resolved images by mutable tag and unconditionally used
  `migrator-latest`. The ask: fail on any `*-latest` reference and deploy the `@sha256:` reference.

### T-702 — Python lockfile and pinned floors (PY-020, IMG-004)
- **Amended 2026-11-04 (T-741):** the distribution security upgrade (`apt-get upgrade` / `apk upgrade`) is back in
  every shipped final stage. The sentence below that a Scout finding on a base package "is now fixed by the
  Dependabot digest bump" held only while the official image had been rebuilt after the security upload; on
  2026-11-05 it had not been, and no digest could clear the gate. The lockfile part of this ticket is unchanged.
- **Status:** Done 2026-09-30 — `uv.lock` (145 packages, universal, hashed) is committed and every
  Python Dockerfile installs from it: `uv export --locked` (fails on drift) → `uv pip install
  --require-hashes --no-deps --prefix=/install`, the `network-assessment` wheel built with `--no-build-isolation`
  against a hash-checked `build` dependency group, and the worker's two SDKs from a `worker`
  group instead of an unpinned `pip install`. uv enters the builder stage from a digest-pinned
  `FROM ghcr.io/astral-sh/uv:0.12.21@sha256:… AS uv` stage (a `FROM` line, so Dependabot's docker
  updater bumps it — it does not read `COPY --from=<image>`) and never reaches a final image.
  `300 · Test Codebase` gains a `lockfile` job (`uv lock --check` + a real hash-verified install
  of the cli / api / worker / build sets into a throwaway prefix on cp314) and `pip-audit` now
  audits the locked export; Dependabot's
  Python ecosystem is `uv`. `apt-get -y upgrade` / `apk upgrade` are gone from all final stages
  and the base digests are current (`python:3.14-slim@sha256:51dafde8…`,
  `node:24-alpine@sha256:ebfe2f90…`); a Scout finding on a base package is now fixed by the
  Dependabot digest bump. The `>=` floors in `pyproject.toml` stay as floors — the lock is the pin.
- **Original description:** 0 of the package's dependency specifiers are pinned and there is no lockfile, so an immutable
`sha-<7>` image is not reproducible (today's resolution accepts `openai 3.x` against a `>=2.45`
floor). Generate a lock (`uv lock` / `pip-compile` with hashes) consumed by all three Python
Dockerfiles, and drop `apt-get -y upgrade` from the final stages once Dependabot's docker coverage
(added in this review) keeps the base digests fresh.

### T-703 — Sign images and verify provenance (RELEASE-003, IMG-012)
- **Status:** Done 2026-10-03 — `200` signs every digest after its gates with cosign keyless
  (`scripts/ci/sign_image.sh`: `cosign sign` + `cosign attest --type slsaprovenance02` with
  BuildKit's own provenance predicate, `builder.id` asserted to be the run) under
  `https://github.com/<owner>/<this repo>/.github/workflows/200-build-images.yml@refs/heads/main`.
  `scripts/ci/verify_signed_digest.sh` is the verifier `310` runs on all five images: `cosign verify` (exact
  identity + issuer), `cosign verify-attestation --type slsaprovenance02`, subject digest = the digest checked,
  `predicate.builder.id` under `https://github.com/<owner>/<this repo>/actions/runs/`. The verifier accepts either
  proof of signing time cosign 3 supports — a Sigstore TSA signed
  timestamp (`--use-signed-timestamps`, what Rekor v2 requires) or Rekor v1's integrated
  timestamp — so it keeps verifying when Sigstore's signing config moves to Rekor v2. Shared cosign release
  `v3.1.3`, installer `sigstore/cosign-installer@6f9f177` (v4.1.2), in `200` and `310`. Anyone who deploys the
  images should make the same checks (README, *Verifying images*). Digests signed before this
  change, rollback targets included, do not verify.
- **Original description:** `200` emits unsigned BuildKit SBOM/provenance attestations; nothing verifies them. Sign every
published digest (cosign keyless with the workflow OIDC identity) and have `210` verify the
signature and the SLSA provenance subject before deploying.

### T-704 — API database connection handling (PY-002)
- **Status:** Done 2026-10-03 — `apps/network-assessment-api/db.py` owns one `psycopg2.pool.ThreadedConnectionPool`
  per process behind a bounded-wait semaphore; `db.connection(dsn)` is the only way the API gets a
  connection: psycopg2's `with conn:` semantics (commit on clean exit, rollback on exception), the
  connection returned to the pool in every case and discarded if the server closed it. Every
  `_get_db()` in `main.py` and the four routers delegates to it (a test asserts no
  `psycopg2.connect(` call site remains outside `db.py`); `_log()` therefore reuses one pooled
  connection per progress line instead of leaking one. The pool is lazy (no connection on import,
  `/health` or in tests) and closed by the lifespan on shutdown. A caller that waits past
  `NETWORK_ASSESSMENT_DB_POOL_TIMEOUT_SECONDS` for one of `NETWORK_ASSESSMENT_DB_POOL_MAX` connections gets a 503 with
  `Retry-After` (new `Outcome.UNAVAILABLE`) rather than a 41st connection on the server. Both
  variables are optional with code defaults (10 / 10; `.env.example`); a deployment has
  to inject nothing new. 18 tests (23 parametrised cases) in `tests/unit/test_network_assessment_api_db_pool.py`.
- **Original description:** `apps/network-assessment-api` opens a new psycopg2 connection per call and never closes it; `_log()` opens one per
progress line (dozens per job). Introduce one connection pool (`psycopg2.pool` or a per-job
connection passed to `_log`) and close connections deterministically.

### T-705 — Blocking I/O in `async def` handlers (PY-003)
- **Status:** Done 2026-12-20 — `test_access` (the route that replaced `test_connection`), `test_connection_aws` and
  `start_discovery` in `apps/network-assessment-api/main.py` are plain `def` (none of them awaits anything), so FastAPI
  runs them in its threadpool. `tests/unit/test_network_assessment_api_body_limit.py` checks that none is a coroutine
  function and, with fake SDK clients and a fake job write, that each blocking call runs in a thread with no event loop.
  Left for later (review of #479): these handlers and the discovery scans, which run as sync `BackgroundTasks`, share
  AnyIO's default limiter of 40 threads, so a start request waits only when 40 scans already run on one API. Moving the
  scans to their own executor belongs with T-706 (durable job execution).
- **Original description:**
`test_connection`, `test_connection_aws` and `start_discovery` perform blocking SDK and database
calls inside `async def`, stalling the event loop and the liveness probe. Make them plain `def`
(FastAPI runs them in the threadpool) or move the blocking work to `run_in_threadpool`.

### T-706 — Durable job execution (DATA-003, DATA-004, DATA-008, REL-008)
Discovery and deliverable generation run in the request-serving processes. The stale-job reaper
added in this review turns dead jobs into `FAILED`; it does not prevent partial writes, duplicate
submissions (no `QUEUED → RUNNING` conditional update, no unique constraint) or lost work on a
redeploy. Design the durable path (queue + worker, or a `heartbeatAt` lease with conditional
transitions) and make the multi-step persistence in `_run_*_discovery` transactional.

### T-707 — Versioned credential-encryption keyring (DATA-006)
`lib/crypto.ts` / `network_assessment/core/credential_crypto.py` use one static `CREDENTIAL_ENCRYPTION_KEY` and
the ciphertext carries no key id, so rotation makes every stored cloud credential and BYO AI key
undecryptable at once. Prefix ciphertext with a key id, accept a keyring, add a re-encrypt job.
Owner decision 2026-12-18 (`REVIEW.md` R-011, decision 4): not built for 1.0. The effect of changing the key is
documented instead (`.env.example`, `README.md`), and both tiers fail closed. The user is told in one plain
sentence on the AI analysis, compliance-check, report and chat paths; for a stored AWS secret the sentence is on the
failed discovery job (the exact sentences are in `.env.example`). This row stays open for after 1.0.

### T-708 — Audit trail and token-at-rest hygiene (DATA-009)
No table records who deleted an engagement, changed a credential or saved an AI key; NextAuth
`Account.{access_token,refresh_token,id_token}` are stored in plaintext. Add an `AuditEvent` table
written by every admin/destructive action and encrypt or drop the OAuth token columns.
Partly done 2026-12-18 (`REVIEW.md` R-011, decision 2): saving, replacing and removing a bring-your-own AI key is
now recorded (who and when) in the settings table, rows `ai.byo.<provider>.history`, and shown on the AI Engine
page. That record sits in the same table an administrator can write to, and it covers AI keys only. The
`AuditEvent` table for every admin action, and the OAuth token columns, are still open. Related and also open: the
web tier's log lines outside the AI paths (discovery, cloud credentials, diagrams, blob storage) still print whole
error objects from the cloud libraries; the AI paths were moved to a class-and-status record on 2026-12-18
(`REVIEW.md` R-011, L10; `apps/network-assessment-web/lib/safe-error-log.ts`).

### T-709 — Cloud-aware core for AWS engagements (UX-001, ARCH-015, ARCH-109)
Inventory, diagram and FinOps pages, remediation links (`learn.microsoft.com`), the SP help modal
and `summarize-error.ts` are Azure-shaped; `POST /publish` hard-codes `AzureBlobDeployer`. Branch
on `NETWORK_ASSESSMENT_APPLIANCE_CLOUD` / the credential platform and add the S3 path (the CLI's `s3_deployer.py`
exists) so an AWS deployment can upload documents and publish portals.

### T-710 — Align the storage-account variable name (ARCH-003)
- **Status:** Done 2026-10-27, by the retirement of the worker (`REVIEW.md` R-016, `TODO.md` T-738). The only reader of
  `NETWORK_ASSESSMENT_STORAGE_ACCOUNT_NAME` was `apps/network-assessment-worker`; it is deleted and the name is gone from
  `.env.example`, which now lists the one name, `AZURE_STORAGE_ACCOUNT_NAME`, that the API and the web tier read. The
  removal is recorded under `Changed` in `CHANGELOG.md`. A deployment that still sets the old name gets no error: the
  name now does nothing.
- **Original description:** The API reads `AZURE_STORAGE_ACCOUNT_NAME` (`apps/network-assessment-api/main.py`); a
  deployment that sets `NETWORK_ASSESSMENT_STORAGE_ACCOUNT_NAME` instead gets a 503 from in-app portal publish. Pick one
  name in `.env.example` and record it under `Changed` in `CHANGELOG.md`.

### T-711 — Regenerate the runtime environment inventory (DOC-003, DOC-002, PROD-003)
- **Status:** Partly done 2026-12-20 — the forward check exists: `tests/unit/test_env_example_inventory.py` (T-733) fails
  when the code reads a name that neither `.env.example` nor `apps/network-assessment-web/.env.example` lists, and when a
  secret-named variable there carries a real value. Still open: the reverse check, a test that fails on a name the two
  files list but nothing reads.
- **Original description:**
`.env.example` declares ~11 variables nothing reads and omits ~12 that are read (including the
contract variable `CREDENTIAL_ENCRYPTION_KEY`); `apps/network-assessment-web/.env.example` covers 8 of the 34
names the web tier reads. Generate both from a grep of `os.environ` / `process.env` and add a
guard test that fails on drift.

### T-712 — Local-admin limiter and break-glass parity (SEC-004, ARCH-010)
`app/api/local-admin/route.ts` keys its limiter on `x-azure-clientip`, which is absent on AWS and
spoofable off Front Door, and the limiter is per replica. Key on the edge-provided client IP for
each cloud (`NETWORK_ASSESSMENT_APPLIANCE_CLOUD`), or move the limit to the database.

### T-713 — Deliverable and diagram HTML injection (SEC-006)
- **Status:** Done 2026-12-20 — `network_assessment/diagram_engine/drawio_generator.py` escapes an html=1 cell label for
  HTML and then for the XML attribute (`_label`), so after parsing the `value` holds HTML-escaped text and a name such as
  `<img src=x onerror=...>` reaches draw.io as text; a newline still becomes a live `<br>`. A style without html=1 (the
  catalogued AWS icons) gets one escape and a real newline (`_plain_label`). `c4_layering.py` no longer escapes before
  the cell helpers do. Tests in `tests/unit/test_diagram_engine.py` parse the generated XML and read `value`. The
  encyclopedia's `| safe` SVG is exported from this XML, so the escaped text is what it embeds.
- **Original description:**
draw.io `html=1` labels are single-escaped and the encyclopedia embeds the exported SVG with
`| safe`; strings from the assessed environment (resource names, tags, NSG descriptions) can carry markup into the PDF
and the Electron renderer. Escape label text for HTML and XML both, and add a test with a hostile
resource name.

### T-714 — Prune dead modules (PY-014)
26 `network_assessment.*` modules are imported by nothing (`modules.{container,dns,hybrid,iam,landingzone,
zerotrust}`, `report_engine.knowledge_transfer`, every `*.diagrams.*`, `core.observed_state_validator`,
…). Delete them or wire them; pair with `REVIEW.md` → R-018 for `network_assessment/review`.

### T-715 — Retry layer and timeout budgets (PY-006, REL-003, REL-004, REL-005)
`with_retry` catches only `NetworkAssessmentRateLimitError`, which nothing raises; the Bedrock client has no
botocore `Config` timeout; the AI budget (~210 s) exceeds the web abort (90 s); the draw.io
`subprocess.run(timeout=60)` kills `xvfb-run` and orphans Electron; `mkdtemp` directories are never
removed. Fix each at its call site and add the `/tmp` cleanup to the discovery finalisers.

### T-716 — Migration and image smoke tests in CI (TEST-108, TEST-109)
No CI runs `prisma migrate deploy` (empty DB and v0.8 snapshot), starts the API or migrator images,
or exercises `210`'s rollback mode. Add a Postgres service job for the migrations, start the
api/migrator images in `200`'s smoke test, and run `TestRealDrawioExport` inside the API image.

### T-717 — Bound request bodies in network-assessment-api
- **Status:** Done 2026-12-20 — `apps/network-assessment-api/body_limit.py` adds `RequestBodyLimitMiddleware`, which answers
  `413 {"detail": ...}` above `MAX_REQUEST_BODY_BYTES` (1 MiB): at once when `Content-Length` declares more, and by counting
  the bytes as the route reads them (nothing buffered) when a body is sent without a length or longer than declared. It sits inside the bearer check, so an unauthenticated
  caller gets 401 before any body is read. No route takes an upload; the largest body the handlers use (30 chat messages
  of 4,000 characters) is far below the limit. Tests: `tests/unit/test_network_assessment_api_body_limit.py`. The web
  tier's chat route forwards only the last 30 messages of at most 4,000 characters (`apps/network-assessment-web/lib/chat-history.ts`,
  the same bounds the API applies; a test in the same file holds the two together), so a long conversation stays under the limit.
- **Original description:**
The adversarial pass (Phase 8 of the v1.0 review) posted a 5 MB authenticated JSON body to
`POST /chat/{engagement_id}`; the API parsed all of it before truncating the message to
`MAX_MESSAGE_CHARS`. Nothing in the application bounds a request body — only the edge or load
balancer does. Add a body-size limit (an ASGI middleware rejecting `Content-Length` above a
declared constant, e.g. 1 MiB, with 413) and a test.

### T-718 — Prune orphaned signatures and attestations in `370-registry-cleanup`
T-703 stores each image's cosign signature and provenance attestation as OCI referrers of the
image digest (cosign 3's default bundle format; on a registry without the Referrers API they hang
off a `sha256-<digest>` index tag). `370` matches only the `*-sha-*` component tags, so it never
deletes them — correct while the image lives, but once `370` removes an image's last tag its
referrers stay behind forever. Extend `370` to remove the referrers of a digest that no longer has
an image tag (`cosign clean --type all` on the digest, or deleting its `sha256-<digest>` index tag
when that is how Docker Hub stores them — confirm on the first signed build which form Docker Hub
uses), behind the same `dry_run` input.

### T-719 — Remove the `network_assessment.core.topology_schema` deprecation shim
`network_assessment.core.topology_schema` became a shim when its classes moved verbatim to
`network_assessment.core.topology.{common,azure,aws}` (`CHANGELOG.md` `[Unreleased]`; change set A of the refactoring
plan `REFACTOR_APP.md` held in `HCW-NetworkEyes_App`, whose remaining change sets B–K are not yet
folded into this backlog). The shim re-exports every name, aliases `TOPOLOGY_SCHEMA_VERSION` to
`AZURE_TOPOLOGY_VERSION` and warns `DeprecationWarning` on import, so an unconverted importer keeps
working for one release; nothing in `network_assessment/`, `apps/` or `tests/` imports it any more. One release after
the split ships (the plan pairs the removal with its AWS gating, change set K; never earlier than the
first release carrying the split): delete `network_assessment/core/topology_schema.py`, delete
`tests/unit/test_topology_shim_warns.py` and the `shim` fixture tests in
`tests/unit/test_topology_split.py`, and run the unit job with `-W error::DeprecationWarning` scoped to
`network_assessment.*` so no shim can be imported silently again. `apps/network-assessment-web/lib/finops/inventory.ts` mirrors the
Azure field shapes and already names `network_assessment/core/topology/azure.py`.

### T-720 — Azure rule registry follow-ups (change set B)
The typed Azure rule registry replaced the API's Engine B and Engine A's Azure rules (`CHANGELOG.md`
`[Unreleased]`; change set B of the `REFACTOR_APP.md` plan held in `HCW-NetworkEyes_App`); change set C
moved it into `packages/network-assessment-azure-engine` (T-721). Left open, in the order the plan takes them:
- Engine B checks dropped without a typed equivalent — return them as `applies_to="live-only"` rules once
  change set D's collectors feed the model: NVA inventory and the per-NVA checks (fewer than two NICs, NIC
  without NSG, IP forwarding without a known NVA publisher), BGP disabled on a gateway with connections,
  BGP peer not Connected, connected peers with zero learned routes, the BGP route summary, Network Watcher
  missing per region, no Log Analytics workspace, workspace retention under 90 days, the NSGs-missing-flow-
  logs count and the gateway metrics summary. Reserve ids from `AZ-NET-034` and `AZ-BCDR-008` onward; the
  downstream lab build (`HCW-NetworkEyes_AddOn`) adopts the same ids and severities through its
  `core-update` PR and must never see one renumbered.
- The "discovery blocked" finding Engine B emitted for a subscription the identity cannot read is gone (the
  registry skips blocked subscriptions, as Engine A always did); the runner's progress log names it. Change
  set C's `FindingsReport.unknowns[]` is where that signal belongs.
- Engine A's metric rules `AZ-NET-008`, `009`, `010`, `016` and `017` key their finding on the subscription
  id rather than the resource, so a second saturated gateway deduplicates into the first. Kept as they were
  so the move stayed verifiable by a differential run; fix each with a version bump.
- Every `learn_url` in the three rule modules is `[VERIFY]` and every framework control reference is a
  `[REVIEW REQUIRED]` compliance claim (plan section 22, item 5); confirm them before the appliance's public
  surface exposes them.
- `RULES_VERSION` and the rule id:version table are pinned together in `tests/unit/test_registry.py`, and
  the lab build pins `rules_digest()` over the same table: bump both, never one.
- Plan change sets C–K are still not folded into this backlog (see T-719).

### T-721 — Engine package follow-ups (change set C)
- **Status:** PyPI publishing withdrawn (owner decision 2026-12-20). The engine is not published to PyPI; it is
  distributed as the wheel, sdist and provenance file attached to each `engine-v*` GitHub Release, which is how the
  AddOn already pins it (by URL and sha256). `PYPI_PUBLISH_ENABLED` stays unset, so the `publish-pypi` job of
  `320-release-engine.yml` is always skipped (left in place, dormant; its header says so). The other bullets below are
  notes that stay true, not open work.

`packages/network-assessment-azure-engine` is the Azure engine and the monorepo consumes it as a uv workspace
member (`CHANGELOG.md` `[Unreleased]`). Open:
- Licence and copyright holder of the package (plan section 22, item 1): decided. The owner chose Apache-2.0
  (2026-10-25) and Hybrid Cloud Works as the copyright holder (2026-10-26); the package's `pyproject.toml` says
  `license = "Apache-2.0"`. The wheel is not published to PyPI (see the status above).
- Withdrawn 2026-12-20 (owner decision): the PyPI name `network-assessment-azure-engine` and trusted publishing (plan
  section 22, item 2; change set J's `320-release-engine.yml`). The monorepo consumes the workspace member and CI
  installs it from the tree before `network-assessment`.
- Model version: the plan declared `TOPOLOGY_MODEL_VERSION = "1.3.0"`; the engine ships `1.4.0` because
  the lab build's normalizer fills fields 1.3.0 lacks (firewall and WAF policies, flow logs,
  `ip_configuration_count`, export provenance). The lab build's `core-update` PR replaces `lab-1.0.0`
  with it and deletes `src/network_assessment/{model,rules,classify,ingestion/normalize}` (plan section
  21); its `/api/health model.version` then reads the engine's `TOPOLOGY_MODEL_VERSION` (`1.5.0` since engine 0.1.2), and its `rules_digest()` pin equals this
  tree's `tests/unit/test_registry.py` table.
- The static cost estimates (`est_monthly_cost_usd`, `azure_network_prices.py`) stay in the monorepo
  (`finops_signals.attach_cost_estimates`); the engine's `AZ-COST-*` findings carry none. If the
  appliance's public surface needs them, add them there, never to the engine.
- `requires-python` is `>=3.15.2,<3.16` in both `pyproject.toml` files (owner decision 2026-11-14, T-743 (4); it was
  `>=3.14` when the plan's section 11 moved it) and CI tests 3.15 only; `uv.lock` has no wheel entries for older lines. A
  developer on an older Python runs `uv python install 3.15`.
- Checked 2026-10-25: the three Dockerfiles and the lockfile CI job that were edited for the workspace member
  (`--no-emit-workspace`, install from the tree) build. The `Docker Build Smoke Test`, `Lab Boundary Image`,
  `Image Scan (Trivy)` and `Python Lockfile Consistency` jobs of `300-test-codebase.yml` are green on `main`
  (https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/runs/40238173093). A published image from
  `200-build-images` is still pending the Docker Hub bring-up (`REVIEW.md` R-013).
- Keep the monorepo's re-export shims (`network_assessment.core.topology.azure` / `.common`,
  `network_assessment.ai_engine.observed_state_enforcer`, `network_assessment.modules.network.analysis.topology_classifier`) until change
  set K removes `topology_schema` (T-719); then import the engine directly where it is cheaper.
- Change set D fills `network_assessment_azure_engine/discovery/` behind the `[azure]` extra;
  `require_azure_extra()` is the guard today.

### T-722 — Least-privilege roles: verify the actions, assign them in the deployment (change set F)
- **Status:** Accepted (owner decision 2026-12-20). The owner accepts the role set below as it is, with its
  `[REVIEW REQUIRED]` mark recorded as accepted. What remains is deployment work outside this repository (creating and
  assigning the roles in a tenant), which this repository does not track.
`docs/roles/network-assessment-bgp-reader.json`, `network_assessment/modules/network/module.yaml`, `.env.example` and the help
modal now carry the roles table of `REFACTOR_APP.md` section 13 (`CHANGELOG.md` `[Unreleased]`). Open:
- Checked 2026-10-25: every action string in the custom role and in `module.yaml` is listed in the Microsoft Learn
  Azure permissions reference (networking, management-and-governance, monitor and security pages under
  https://learn.microsoft.com/azure/role-based-access-control/permissions/); `Microsoft.Network/*/read` is a wildcard
  and is the read part of the built-in Reader role. `tests/unit/test_role_docs.py` pins the six names. Still to do by
  whoever creates the role, against their own tenant:
  `az provider operation show --namespace Microsoft.Network -o json | ConvertFrom-Json` (PowerShell) and
  look for each of the six names; then `az role definition create --role-definition
  '@docs/roles/network-assessment-bgp-reader.json'` from a checkout of `main` that carries the file.
- `[REVIEW REQUIRED]`, accepted by the owner on 2026-12-20: the role set itself (Reader + the optional reader roles +
  the custom role) is an owner decision on what the appliance identity may read; Cost Management Reader and Log Analytics
  Reader are only needed for the live cost and Traffic Analytics rules.
- Deployment note (outside this repository): an Azure deployment of the images needs an `azurerm_role_definition` from
  the JSON (`assignable_scopes = var.assessment_scope_ids`) and `azurerm_role_assignment` for Reader on
  every assessed scope plus the optional roles behind `var.enable_live_rules`; an AWS deployment is
  unaffected (its read-only role is the existing STS AssumeRole path). Record the acceptance run
  with exactly these roles (zero `HTTP 403` warnings in the progress log) under `REVIEW.md` → R-008.
- The modal still describes a service principal; change set G turned it into managed-identity guidance.

### T-723 — Managed identity in the deployment; retire the client-secret contract (change set G)
- **Status:** Accepted (owner decision 2026-12-20). The owner accepts the credential chain below as it is, with its
  `[REVIEW REQUIRED]` mark recorded as accepted. The remaining bullets are deployment notes for whoever deploys the
  images, outside this repository.
`network_assessment.core.auth.build_azure_credential` is the one Azure credential; the service-principal secret path,
Prisma's `spClientId`/`spSecretEnc` and `AZURE_CLIENT_SECRET` are gone (`CHANGELOG.md` `[Unreleased]`;
`tests/security/test_no_client_secret.py`, `tests/security/test_forbidden_env.py`). Open:
- Deployment note (outside this repository): an Azure deployment creates a user-assigned managed
  identity, attaches it to the api and web Container Apps (and to the worker only until it is removed, T-738) and sets
  `AZURE_CLIENT_ID` on each; it
  must not pass any `AZURE_CLIENT_SECRET` secret or set any variable of
  `network_assessment.core.auth.FORBIDDEN_CREDENTIAL_ENV` (the api refuses to start). An AWS deployment
  keeps the STS AssumeRole path (`aws_secret_access_key` on the credential form stays, encrypted at rest).
- The Prisma migration `20261010000016_drop_sp_secret` drops two columns and is destructive; the migrator
  job runs it on the deployment's next release. Engagements that stored a service principal need the
  identity assigned the T-722 roles on the same subscriptions before their next discovery; `POST
  /discovery/test-access` (the form's **Test access** button) shows which subscriptions are still missing.
- `[REVIEW REQUIRED]`, accepted by the owner on 2026-12-20: the credential chain keeps workload identity, managed identity, Azure CLI, Azure
  PowerShell and Azure Developer CLI (owner instruction: `DefaultAzureCredential` with exclusions, not
  `ManagedIdentityCredential` alone, so `az login` works locally). Confirm that the developer paths are
  acceptable inside the appliance image, or exclude them there too behind `NETWORK_ASSESSMENT_APPLIANCE_CLOUD`.
- The web tier's `@azure/identity` (Blob, AI) is unchanged and already uses `DefaultAzureCredential`
  without exclusions; align it with the factory's exclusions when the web tier is next touched.

### T-724 — Entra bearer on the internal routes: app registration, role and web identity in the deployment (change set H)
- **Status:** Accepted (owner decision 2026-12-20). The owner accepts the shared token as a second accepted bearer and
  the role name `Discovery.Run`, with the `[REVIEW REQUIRED]` mark recorded as accepted. The remaining bullets are
  deployment notes for whoever deploys the images, outside this repository.
`apps/network-assessment-api/entra.py` validates Entra tokens for `NETWORK_ASSESSMENT_ENTRA_AUDIENCE` and the `internal` router requires
the `Discovery.Run` role; the shared token `NETWORK_ASSESSMENT_API_TOKEN` stays accepted so a deployment can move one
container at a time (`CHANGELOG.md` `[Unreleased]`; `tests/unit/test_network_assessment_api_auth.py`,
`tests/security/test_profile_refused.py`). Open:
- Deployment note (outside this repository): an Azure deployment creates the api's app registration with
  `identifier_uris = ["api://<name>"]` and an app role `Discovery.Run`, assigns that role to the web
  container's user-assigned identity, and sets `NETWORK_ASSESSMENT_ENTRA_TENANT_ID` and `NETWORK_ASSESSMENT_ENTRA_AUDIENCE` on the api
  and `NETWORK_ASSESSMENT_ENTRA_AUDIENCE` on the web container; once both are in place it may drop `NETWORK_ASSESSMENT_API_TOKEN` from
  both containers (the api refuses to start with neither). An AWS deployment has no Entra
  tenant and keeps the shared token.
- Checked 2026-10-25: the two accepted issuers (`https://login.microsoftonline.com/<tenant>/v2.0` for v2.0 tokens and
  `https://sts.windows.net/<tenant>/` for v1.0 tokens) are the ones Microsoft Learn documents ("Access tokens in the
  Microsoft identity platform", its example v1.0 token carries the trailing slash). The app registration's
  `requestedAccessTokenVersion` decides which one arrives, and accepting both is correct either way, so no real token
  is needed to settle this.
- `[REVIEW REQUIRED]`, accepted by the owner on 2026-12-20: keeping the shared token as a second accepted bearer while Entra is configured, and
  the role name `Discovery.Run`; the plan's end state is Entra only.
- The plan's public read routes (`/api/health`, `/api/rules`, `/api/assessments/current/*`, section 8) do
  not exist in the Core yet; when change set D adds them they are registered on `app` (or a `public`
  router), never on `internal`, and `tests/unit/test_network_assessment_api_auth.py` keeps the protected list.
- The web tier's `lib/blob.ts` and `lib/ai-engine.ts` still build `DefaultAzureCredential` without the
  exclusions `network_assessment.core.auth.build_azure_credential` applies (T-723).

### T-725 — Engine independence: keep the no-I/O proof green as discovery and AWS move (change set E)
`tests/unit/test_engine_has_no_io.py` holds the import boundary of `network_assessment_azure_engine`
(`CHANGELOG.md` `[Unreleased]`). Open:
- Change set D adds `discovery/` modules that import the Azure SDK; they are the one allowed place, and the
  test's `CLOUD_ROOTS` check keeps them there. Nothing under `discovery/` may import `network_assessment.*` either.
- Change set K moves the AWS rules out of `network_assessment/ai_engine/analysis_engine.py`; until then the wrapper is the
  only caller of `evaluate()` that also writes to the store (`EngagementStore.write_findings_report`), and
  `network-assessment analyze` passes the loaded topologies in rather than having `run()` load them (deviation from the
  plan's sketch, recorded in the CHANGELOG entry).
- The dynamic check runs `python -I` against the workspace-installed package; a wheel built by
  `tests/packaging/test_engine_wheel.py` is the stronger proof and already imports in a clean venv.

### T-726 — Resource Graph discovery: acceptance run, live collectors into the package, remove the ARM loop (change set D)
`network_assessment_azure_engine.discovery.resource_graph` builds the model; `NETWORK_ASSESSMENT_DISCOVERY_BACKEND=arm` keeps the
old loop for one release (`CHANGELOG.md` `[Unreleased]`). Open:
- `[VERIFY]` Acceptance with a Reader-only identity (the T-722 role set, no write role): zero
  `HttpResponseError` from list calls, every live-only rule in `unknowns[]` until the optional roles are
  added, and the wall time for a 500-resource subscription recorded here — seconds, not minutes. No cloud
  was reachable from the session that wrote the code, so nothing below has run against a tenant.
- `[VERIFY]` The Resource Graph column shapes the attach functions read: `SecurityResources`
  `properties.metadata.{categories,severity,description,remediationDescription,implementationEffort,threats,userImpact}`
  and `properties.resourceDetails.{Id,ResourceType}`; `ResourceContainers`
  `properties.managementGroupAncestorsChain[]` and `properties.details.parent.id`; VM `plan` column and
  `properties.networkProfile.networkInterfaces[].id`; NIC `properties.enableIPForwarding`.
- Every bound in the package's `[azure]` extra (`packages/network-assessment-azure-engine/pyproject.toml`): checked against PyPI on
  2026-10-25 (each lower bound is the newest release, no next major exists); that the SDK calls behave as coded stays open
  until the acceptance run above, which needs a tenant and so cannot be done from an agent session.
- The live collector bodies still live in `network_assessment/modules/network/discovery/azure_discovery.py` and run from
  `_run_live_collectors`; the plan's `discovery/live_bgp.py`, `live_metrics.py`, `live_diagnostics.py`,
  `live_cost.py` and `live_law.py` in the package are the next move (they need `with_retry` and
  `redact_exception` or equivalents inside the package first, since the engine imports nothing from `network_assessment`).
- The registry has no NVA live rule and the renderer no Defender section; `nvas` and `defender_assessments`
  are attached and carried but not yet read by a rule (plan section 7.B/7.D). Add them as rules AZ-NET-034+
  through `scripts/author-rules`-style authoring upstream, never by editing findings by hand.
- Remove the `arm` backend, `_run_arm`, `_discover_subscription` and the fifteen ARM list collectors in the
  release after the acceptance run; `tests/unit/test_azure_discovery.py` keeps only the live-collector tests.
  `tests/unit/test_azure_discovery_real_compute_sdk.py` (the real-SDK guard for `_collect_nvas`) and the
  `azure-mgmt-compute` entries of the `enrichment` and `api` extras go with the loop (change the lock with `uv lock`).
- While the `arm` backend lives, `_collect_nvas` stores `str(vm.storage_profile.os_disk.os_type)`, and the SDK's
  `OperatingSystemTypes` is a `(str, Enum)`, so `str()` gives `OperatingSystemTypes.LINUX` (verified with
  azure-mgmt-compute 39.0.0; 38.4.0 defines the enum the same way) where the Resource Graph backend stores `Linux`
  and the mocked tests assert `Linux`. Nothing reads the value yet (the web inventory page only declares the
  field). Fix with `getattr(os_type, "value", os_type)`, or drop it with the loop; tighten `_os_family` in the
  guard when it is fixed.
- Deployment note (outside this repository): a deployment may set `NETWORK_ASSESSMENT_SCOPES` (space-separated scopes) and
  `NETWORK_ASSESSMENT_DISCOVERY_BACKEND`; the Azure identity needs no `Microsoft.Compute` or
  `Microsoft.Security` SDK permissions beyond Reader for the Resource Graph tables.

### T-727 — Lab boundary image: first CI build, and the API Dockerfile into the root file (change set I)
`Dockerfile` builds `EDITION=appliance` (default) and the build-only `EDITION=lab`; `300-test-codebase.yml`
`lab-image` proves the boundary; `network_assessment_azure_engine.edition` is the proof (`CHANGELOG.md` `[Unreleased]`;
`tests/security/test_lab_boundary.py`). Open:
- Verified 2026-10-11: the `lab-image` job ran green on the change-set PR (#198, head 71e6157) and on the first
  `300-test-codebase.yml` run from `main` after the merge (ba0c983): the build succeeds, the `CMD` proof prints
  `lab edition: boundary holds` and exits 0, every `import azure|msal|boto3` and `python -m pip` fails,
  `IDENTITY_ENDPOINT` refuses the start, `id -u` is 1001. The stages were written without a Docker daemon; CI is
  the only place they have run.
- `apps/network-assessment-api/Dockerfile` still stands alone; the plan folds its body into the root file as the
  `final-appliance` stage body and deletes it. The two files share every convention already (uv stage, lock
  export, pip removal, uid 1001, draw.io), so the fold is a move, not a rewrite; `200-build-images.yml`'s
  matrix `file:` entries change with it.
- `network-assessment:lab` must never appear in a registry: `test_lab_boundary.py` checks `200-build-images.yml`
  for it; keep that check when the image workflow changes.
- The AddOn builds its deployable lab image from the published engine with the same pattern (its
  `infrastructure/docker/Dockerfile`); once the engine wheel is released (T-728; the AddOn pins the GitHub Release asset by URL and sha256) its `edition.py` can import
  `network_assessment_azure_engine.edition` instead of carrying its own copy.

### T-728 — Engine release and OIDC registry login: the owner steps (change set J)
- **Status:** Partly done 2026-12-20 — the Docker Hub repository, the OIDC connection with both rulesets, the build on
  `main` and the first release through it are done (release `v0.9.0`, below). Docker Scout works under the OIDC login:
  in run 50422953801 of `200` (the push of `d89c288f` to `main`, 2026-12-19) every Docker Scout step of `build-images`
  (CLI and API) and `build-web` (web and migrator) is green with no extra credential. The AddOn has adopted the engine
  wheel: its `pyproject.toml` pins `engine-v0.1.5` on the `# ENGINE_REF 0.1.5` line. The two items that were left are
  decided (owner decision 2026-12-20): PyPI publishing is withdrawn (first bullet, and T-721), and release images stay
  `linux/amd64` only (the `[DECISION]` bullet below). Nothing in this row is open; it is kept for the record of how
  the connection is filled in.
`320-release-engine.yml` publishes the engine wheel by trusted publishing on `engine-v*` tags; `200` and `310`
log in to Docker Hub through its OIDC connection (`CHANGELOG.md` `[Unreleased]`; `tests/security/test_image_repository_name.py`).
Nothing publishes until the owner flips the variables below. Open, in order:
- Withdrawn 2026-12-20 (owner decision; T-721): PyPI publishing. The steps below are not to be followed; they are kept
  as history. **PyPI trusted publisher.** In a browser, at
  <https://pypi.org/manage/account/publishing/>, add a pending publisher with PyPI project name
  `network-assessment-azure-engine`, owner `saulpatinojr`, repository `HCW-NetworkEyes_App`, workflow
  `320-release-engine.yml`, environment left blank. Then, PowerShell:

  ```powershell
  gh variable set PYPI_PUBLISH_ENABLED --body true --repo saulpatinojr/HCW-NetworkEyes_App
  ```

  Success looks like: `gh variable list --repo saulpatinojr/HCW-NetworkEyes_App` shows
  `PYPI_PUBLISH_ENABLED  true`. Until then the `publish-pypi` job is skipped and the tag still builds,
  tests and attaches the wheel to the GitHub Release.
- `[REVIEW REQUIRED]` **Docker Hub repository and OIDC connection** (the repository is renamed from `cna` to
  `img-ne-appliance-app` by the owner's convention `img-<short name>-<job>-<type>`, 2026-10-25; the old `cna`
  repository holds a different image and this repository never touches it again). Docker's own pages:
  <https://docs.docker.com/security/authentication/oidc-connections/rulesets-claims> and
  <https://docs.docker.com/security/authentication/oidc-connections/troubleshoot>. In this order:
  1. In a browser at <https://hub.docker.com/>, in the **hybridcloudworks** organisation, create the **public**
     repository `img-ne-appliance-app` with the description `NetworkEyes appliance image, published by
     HCW-NetworkEyes_App.`
  2. At <https://app.docker.com/>, in the same organisation, open **Identity & auth** → **OIDC connections** →
     **Create OIDC connection** (provider GitHub Actions). The owner has done this: the connection is named
     `cnt-networkeyes-github-app`, and its page has an **Edit** button and two tabs, **Rulesets** and **Failures**.
     It holds two rulesets. A ruleset is the connection's rule for which GitHub run may receive a short-lived Docker
     Hub login, and what that login may do. Each one is filled in the same way in the edit form:
     - **Name and subject claim.** The subject claim is the name GitHub gives a run; use the immutable form (GitHub's
       owner and repository ids, so a rename never breaks it). `rule-ne-github-app`, for `200-build-images.yml`:
       `repo:saulpatinojr@34853639/HCW-NetworkEyes_App@1173847343:ref:refs/heads/main`. `rule-ne-release`, for
       `310-release-version.yml`: `repo:saulpatinojr@34853639/HCW-NetworkEyes_App@1173847343:ref:refs/tags/v*`.
     - **Read public repositories:** ticked. The saved ruleset shows this as a resource named `*/*/public` with the
       scope `SCOPE-IMAGE-PULL`. It is this tick box; it cannot be entered as a repository name.
     - **Repository:** choose `hybridcloudworks/img-ne-appliance-app` from the pull-down (the field takes no typed
       text), and in **Scopes** beside it choose Image Push (the saved ruleset shows `SCOPE-IMAGE-PUSH`). **Add
       repository** adds another row; none is needed.
     - **Docker Build Cloud:** leave empty.

     Why two rulesets and not one: `310-release-version.yml` promotes the image `200` built instead of building one,
     and its run is a tag, so its subject is `repo:saulpatinojr@34853639/HCW-NetworkEyes_App@1173847343:ref:refs/tags/vX.Y.Z`,
     which the ruleset for `main` does not match. It is a second ruleset, not a second rule inside the first. Image
     Push is push access to the repository, not a limit to four tag names: `310` is written to add only the four
     version tags (`X.Y.Z`, `api-X.Y.Z`, `web-X.Y.Z`, `migrator-X.Y.Z`; the worker image was retired on 2026-10-27,
     T-738) to digests `200` scanned and signed, and what limits who can run it is the GitHub tag ruleset (see "Who
     can mint the Docker token through a tag" below) and review of the workflow file.

     What was read and what was not (2026-12-18): `rule-ne-github-app` was read from the owner's screenshots of the
     connection's page, with exactly the two resources above. `rule-ne-release` was created by the owner that day
     from the values above; its saved contents were not read back. What is proven is that the release run of
     `v0.9.0` logged in to Docker Hub and created its tags through it ("Release `v0.9.0`" below). Whether a release
     would also work with **Read public repositories** left unticked was not tested. Earlier wording here said the
     tag ruleset needs "Image Push only" and gave the repository as text to type; the form works as described above.

     Copy the connection id the page shows.
  3. PowerShell, which reads the id from the prompt so nothing is retyped into the command:

  ```powershell
  $conn = Read-Host "Docker Hub OIDC connection id"
  gh variable set DOCKERHUB_NAMESPACE --body hybridcloudworks --repo saulpatinojr/HCW-NetworkEyes_App
  gh variable set DOCKERHUB_CONNECTION --body $conn --repo saulpatinojr/HCW-NetworkEyes_App
  ```

  Do NOT set `DOCKERHUB_ENABLED` yet. The dry run below needs only these two variables and is what proves the
  connection; a failed exchange reads `unable to exchange OIDC token` and means the connection id, the subject claim or
  its repository scope is wrong (see the troubleshooting page). When the dry run is green and the Scout decision below
  is settled, switch publishing on:

  ```powershell
  gh variable set DOCKERHUB_ENABLED --body true --repo saulpatinojr/HCW-NetworkEyes_App
  ```

  Success looks like: the next push to `main` that touches a Dockerfile runs `200-build-images.yml` with the
  `Log in to Docker Hub` step green and no `password` input in its log. Only after that first green real run, remove
  the old secret (`gh secret delete DOCKERHUB_TOKEN --repo saulpatinojr/HCW-NetworkEyes_App`).
- `[REVIEW REQUIRED]` **Dry run of the Docker Hub connection, before `DOCKERHUB_ENABLED` is set.** After this is
  merged to `main` (the job only runs there, because the connection's ruleset names `refs/heads/main`): in the
  browser, **Actions** → **200 · Build Container Images** → **Run workflow**, branch `main`, tick **rehearsal**,
  **Run workflow**. One run executes one job, `rehearse-docker-login`. Success looks like: `Log in to Docker Hub` green
  (the subject claim matches the ruleset), `Push the rehearsal image by digest` green (the Image Push scope), and
  `Read the pushed digest back` printing `Docker Hub accepted the login and the push`. The job goes further than the
  login: it pushes a one-layer image by digest with BuildKit provenance and the SBOM, has Docker Scout analyse it with
  the call the real build makes, signs and attests it with `scripts/ci/sign_image.sh`, verifies it with
  `scripts/ci/verify_signed_digest.sh` exactly as `tag-images` and `310` do, first checks that the not-yet-existing tag
  `rehearsal-<run id>` is read as absent (`scripts/ci/registry_digest.sh` status 1), which proves the live wording of
  Docker Hub's missing-tag error on the first run (if the wording differs, `310` and `find_release_image.sh` fail
  closed with "could not ask" instead of treating a new tag as absent), then gives the digest that one tag and reads
  it back. It deletes nothing. It leaves on Docker Hub the `rehearsal-<run id>` tag, the digest and
  cosign's signature and attestation artefacts, and in the public Sigstore transparency log the entries for that
  signature (public, and not removable); remove the Docker Hub objects by hand if you want them gone (whether and
  when Docker Hub deletes an untagged digest was not checked against Docker's documentation, and `370` does not match
  the rehearsal tag). It signs under the production identity (`200-build-images.yml@refs/heads/main`), so only the label
  `rehearsal=true`, the absence of a `tag-images` job and of any `sha-<7>` tag tell its digest from a real one; its run
  id is accepted by `scripts/ci/find_release_image.sh` on purpose (see the header of the job). It runs in its own
  concurrency group. The real build jobs stay skipped. If it fails, the failing step prints the three likely causes (mutable instead of immutable
  `sub`, the ruleset missing the repository, the scope missing); open the connection's **Failures** tab in Docker
  Home for the claims Docker received. Docker's guide:
  <https://docs.docker.com/security/authentication/oidc-connections/troubleshoot>. Then close the tickets that
  waited on the connection and set `DOCKERHUB_ENABLED`. What the dry run cannot prove, and the first real build
  therefore must: the wiring of `tag-images` (its digest table and the verify-before-tag gate), the hand-over of the four
  real digests between jobs, the revision label that `docker/metadata-action` puts on the real images, and `310`. None
  of these had run when this was written; all of them have since, `310` included (release `v0.9.0` of 2026-12-18,
  below).
  Update 2026-10-25: the first real build tagged the CLI image `3762d27`, not `sha-3762d27` (empty `sha_prefix`, now `sha-`); the stray tag can be deleted by hand on Docker Hub, no `370` pattern matches it.
- **Docker Scout and the OIDC credential: settled 2026-12-20, no token needed.** Every Docker Scout step of run
  50422953801 is green after the OIDC login alone, so the paragraph below is history. It read: the real build jobs call
  `docker/scout-action` after the OIDC login with no extra credential. Whether Scout accepts that credential is unknown until the dry run above
  (its `Docker Scout analyses the rehearsal digest` step is the rehearsal). If it fails, the step says so: Scout
  then needs a Docker Hub personal access token (the action's `dockerhub-user` / `dockerhub-password`, from a
  secret), which must be created, stored and wired into `200` BEFORE `DOCKERHUB_ENABLED` is set, or every real
  build fails at its first Scout step.
- `[DECISION]`, confirmed by the owner on 2026-12-20: **The release image is `linux/amd64` only.** `310` used to build and push `linux/amd64,linux/arm64`;
  it now promotes the image `200` built, which has no `platforms:` setting and so is whatever the runner builds,
  amd64. If an arm64 release image matters, add `platforms: linux/amd64,linux/arm64` to the build steps of `200`
  (the Scout, signing and smoke steps then need to follow) and decide it deliberately; nothing else restores it.
- **Releasing, once `DOCKERHUB_ENABLED` is set and `200` has built (owner steps; dry run first).** (1) Dry run: in the
  browser, Actions, **310 · Release CLI Tool**, **Run workflow**, branch `main`, leave `dry_run` ticked (the default).
  It finds and verifies the image of the latest build and prints what it would promote, with the commit it was built
  from; it logs in for nothing and creates nothing. (2) Tag that commit (bash or PowerShell: `git tag vX.Y.Z <sha>`,
  `git push origin vX.Y.Z`). `310` accepts a tag on a documentation-only commit after a build, because nothing `200`
  builds from changed since. A tag on a commit that changed a file in `200`'s `on.push.paths` after the last build fails
  with the file names: tag the commit the dry run names instead (the message names that commit). (3) The step `Promote the digests to the
  release tags` gives the four images their version tags (`X.Y.Z` on the CLI image, `<component>-X.Y.Z` on the others)
  in two phases: phase 1 checks all four and creates nothing if any tag already exists with another digest (the message
  names the tag and both digests and says that no release tag was created); phase 2 creates the missing ones and reads
  each back. A re-run skips tags that are already correct, so it is safe. If a post-check fails ("After creating it,
  `<component>-X.Y.Z` resolves to ... expected ..."), that tag exists with the wrong digest: delete it on Docker Hub
  (Repository, Tags) and re-run; a re-run refuses to move an existing tag, and so does it if the tag was created by
  something else. The release notes list each version tag, its build-time tag and its digest; the version tags are
  permanent, and `370` keeps the sha tags that share an image with them. A release made before this change tagged
  only the CLI image, so the other images of that release can still age out.
- **Release `v0.9.0` is out (2026-12-18). The steps that made it are kept here as the recipe for the next release.**
  The owner decided on 2026-12-18 that the release to tag was `v0.9.0` and that `1.0.0` waits for the Critical and High
  rows of the v1.0 findings register (`REVIEW.md` R-022; the order with the security review is R-021). What happened,
  read that day from GitHub and from Docker Hub's public tag list:
  - The dry run (<https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/runs/50257006285>) was green and named commit
    `bc94ebaeddafec17921c49dfb4c6f6c12ba2f208` as the head of `main`.
  - The owner added the Docker Hub ruleset `rule-ne-release` (step 1) and pushed the tag `v0.9.0` on that commit.
  - The release run (<https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/runs/50272775045>) finished with both jobs
    green, and the release <https://github.com/saulpatinojr/HCW-NetworkEyes_App/releases/tag/v0.9.0> was published at 10:08 UTC.
  - Docker Hub shows `0.9.0`, `api-0.9.0`, `web-0.9.0` and `migrator-0.9.0`, each with the digest (the image's
    fingerprint) that the release notes list for it.

  `310` reads neither the changelog nor the version numbers in `pyproject.toml` and
  `apps/network-assessment-web/package.json`: the version it uses is the tag's name without the `v`. Those files are
  still set to the new version first, in a pull request, so the images and the documents agree. The steps, in order:
  1. **The Docker Hub ruleset for release tags (once; done on 2026-12-18, nothing to do for the next release).**
     Without it a release stops at `Log in to Docker Hub`. It is the ruleset `rule-ne-release` on the connection
     `cnt-networkeyes-github-app`; how it is filled in, and what was and was not read back, is in step 2 of "Docker
     Hub repository and OIDC connection" above. To look at it: <https://app.docker.com/>, organisation
     **hybridcloudworks**, **Identity & auth** → **OIDC connections**, open the connection, tab **Rulesets**. You
     should see two rulesets.
  2. **Wait for the build of the version change.** The commit that sets the new version changes
     `pyproject.toml`, which `200` builds from, so merging it starts
     <https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/200-build-images.yml>. Wait until that run
     is green, `tag-images` included. If it fails its Docker Scout gate, there is no image to
     release: fix that first.
  3. **Dry run.** At <https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/310-release-version.yml>:
     **Run workflow**, branch `main`, leave **dry_run** ticked, **Run workflow**. You should see a summary titled
     "310 dry run: nothing was logged in, tagged or released" with a table of four digests, a "head of main" commit and
     a "built from commit". If it fails instead, the red step names the cause (no image found, or a signature that
     does not verify); do not tag.
  4. **Tag the commit the dry run named as "head of main".** This cannot be undone: the ruleset forbids moving or
     deleting a `v*` tag, and the version tags on Docker Hub are permanent. PowerShell, run in a clone of this
     repository; it asks for the version and for the commit (paste the 40 characters from the dry run's summary) and
     refuses to tag if `main` has moved since. `v0.9.0` was tagged with a line of the same shape and the same guard,
     run in a fresh clone; these exact lines have not been run:

     ```powershell
     $ver = Read-Host "The version to release, without the v (for example 0.10.0)"
     $sha = Read-Host "The 'head of main' commit from the 310 dry run (40 characters)"
     git fetch origin main; if ((git rev-parse origin/main) -eq $sha) { git tag -a "v$ver" $sha -m "NetworkEyes v$ver"; git push origin "v$ver" } else { Write-Host "Stop: main has moved since the dry run. Run the dry run again and use its commit." }
     ```

     You should see `* [new tag] vX.Y.Z -> vX.Y.Z` with your version, and a new run of `310 · Release CLI Tool` for
     the tag. Just above it GitHub prints `Bypassed rule violations for refs/tags/vX.Y.Z` and `Cannot create ref due
     to creations being restricted`. That is not an error: it is the ruleset "Protect release tags" saying it let a
     repository administrator create the tag (see "Who can mint the Docker token through a tag" below).
  5. **Check the result.** The run's two jobs (`Find and verify the image`, `Promote and release`) are green; the
     release page for the tag exists (for `v0.9.0`: <https://github.com/saulpatinojr/HCW-NetworkEyes_App/releases/tag/v0.9.0>) and its
     table lists the four version tags (`X.Y.Z`, `api-X.Y.Z`, `web-X.Y.Z`, `migrator-X.Y.Z`) with their digests. If
     `Log in to Docker Hub` fails, the ruleset of step 1 is missing or its subject is wrong (the run prints the three
     likely causes, and the connection's **Failures** tab shows what Docker received); fix it and re-run the failed
     job, which is safe. If the post-check fails, follow the bullet above ("If a post-check fails").

  Two things about `v0.9.0`, neither a fault. Its release notes have a second part that GitHub writes by itself, the
  list of pull requests merged since the previous tag; the previous `v*` tag was `v0.8.0` of 2026-06-16, so that list
  is long. And `v0.1.0` and `v0.8.0` gave no `api-`, `web-` or `migrator-` version tags; `v0.9.0` is the first release
  with all four.
- **Who can mint the Docker token through a tag.** The ruleset "Protect release tags"
  (<https://github.com/saulpatinojr/HCW-NetworkEyes_App/rules/25778333>, read again with
  `gh api repos/saulpatinojr/HCW-NetworkEyes_App/rulesets/25778333` on 2026-10-25, last updated 2026-10-25 10:09
  local time: target tags, include `refs/tags/v*`, enforcement active, rules `deletion`, `non_fast_forward`, `update`
  and `creation`, one bypass actor, `RepositoryRole` id 5 with mode `always`; GitHub's API documents id 5 as the
  Admin role) limits who can create a `v*` tag: with the `creation` rule only the bypass actor can. Earlier readings of
  this ruleset (no `creation` rule, no bypass actor) are out of date. The run uses the workflow file at the tagged
  commit, and its OIDC subject `...:ref:refs/tags/vX.Y.Z` matches the Docker Hub ruleset `rule-ne-release`. The
  credential it obtains can push to `img-ne-appliance-app`; `310` as written only adds version tags to digests it
  verified, but a tag on a commit whose workflow file was edited could do more, so the bypass actor (repository
  administrators) is the group to trust. Adding an environment with required reviewers on the release job would
  narrow it further; that is an owner decision. Pull request
  https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/299 makes the `protect-release-tags` payload of
  `390-repository-admin.yml` equal this live ruleset (it would otherwise drop `creation` and the bypass actor on apply);
  until it merges, do not run that task with `apply` ticked.
- Checked 2026-10-25: `DOCKERHUB_OIDC_CONNECTIONID` and the `id-token: write` permission are in Docker's OIDC connection
  guide (https://docs.docker.com/security/authentication/oidc-connections/create-manage/), which asks for
  `docker/login-action` 4.5.0 or later (the pin is 4.6.0); `DOCKERHUB_OIDC_EXPIREIN` is in the action's README
  (default 300; the README on the default branch allows up to 21600, the workflows stay at or under 3600, which
  `tests/security/test_publish_workflow_safety.py` pins). `actionlint` runs in CI (`Workflow Lint (actionlint)`).
- **First engine release: done (checked 2026-10-24).** `engine-v0.1.0` was published on 2026-10-12 by
  `320-release-engine.yml` (run 38205653284, success). The GitHub Release carries
  `cna_azure_network_engine-0.1.0-py3-none-any.whl` (sha256 `a609b80059fca7b22057b464a0c41895b324e21dc3e28d569a6e0894e94bd1ba`)
  and `cna_azure_network_engine-0.1.0.tar.gz`, both published under the engine's earlier name (before the rename of 2026-10-27; a release under the new name needs a version above 0.1.0, because the tag `engine-v0.1.0` exists). The PyPI step stays off until `PYPI_PUBLISH_ENABLED` is
  `true` (first bullet), so `pip download network-assessment-azure-engine` does not work yet. **The AddOn has adopted
  it** (corrected 2026-12-20; this bullet said earlier that it had not): `HCW-NetworkEyes_AddOn`'s `pyproject.toml` pins
  the wheel of `engine-v0.1.5` by URL on its `# ENGINE_REF 0.1.5` line, its `core-update.yml` bumps it, and the ported
  copy under `src/network_assessment` was deleted there on 2026-11-08 (its ADR-0006). Its `UPSTREAM.md` (until
  2026-12-21 `docs/whats-new-upstream.md`) records each adoption.
- Consumers: the digests are in the step summary of `tag-images` (`200-build-images.yml`) and in the `310` release
  notes (with each image's version tag); nothing is written to the repository. The `*-latest` tags move only while the built
  commit is the tip of the default branch or an ancestor of it with nothing between them that `200` builds from; a
  re-run of `tag-images` is the recovery, and they may legitimately stay unmoved when a later commit changed a build path. A consumer pins by digest and verifies the cosign signature.

### T-729 — AWS extra: move the AWS modules under `network_assessment/aws/` with shims (change set K)
`boto3` is the `[aws]` extra; the AWS paths are guarded by `network_assessment.aws` (`CHANGELOG.md` `[Unreleased]`;
`tests/packaging/test_azure_only_install.py`). Open:
- The plan moves `network_assessment/modules/network/discovery/{aws_discovery,aws_network}.py`,
  `network_assessment/modules/security/discovery/aws_security.py`, `network_assessment/delivery_portal/s3_deployer.py`,
  `network_assessment/ai_engine/mcp_client/aws_mcp_client.py`, the Bedrock branch of `network_assessment/ai_engine/chat_agent.py`,
  `network_assessment/diagram_engine/data/aws_shapes.json`, `network_assessment/modules/network/diagrams/{vpc_topology,tgw_topology,
  account_hierarchy}.py`, `CRITICAL_TRIGGERS_AWS` and the `_check_aws_*` rules of `analysis_engine.py` under
  `network_assessment/aws/` with re-export shims at the old paths for one release. This change gated them in place; do the
  move as its own PR, together with the AWS rules leaving `AnalysisEngine` (T-725).
- Deployment note (outside this repository): the published images carry the extra, so nothing changes for an AWS
  deployment; a future Azure-only image (`--extra api` without `--extra aws`) is the moment an Azure deployment stops
  shipping boto3.
- Checked 2026-10-25: `network_assessment/modules/network/module.aws.yaml` now lists exactly the IAM actions the network collector
  calls (it had missed the security group, network ACL, region, Network Firewall and WAFv2 calls and listed five
  actions nothing calls), and each name exists in the AWS Service Authorization Reference.
  `tests/unit/test_aws_permissions_match_collector.py` keeps the two in step. The AWS read-only policy of a
  deployment is built from this file, so a deployer should re-read it. The other AWS modules (`aws_security.py`, the
  S3 deployer, the Bedrock client) have no permission manifest yet.
- Keep `tests/conftest.py`'s skip in step with the marker: an `@pytest.mark.aws` test that runs green
  without `boto3` is not testing the AWS path.
- The change-set-A shims (`network_assessment/core/topology_schema.py` and the five analysis shims, T-719) and the `arm`
  discovery backend (T-726) are one-release deprecations the plan does not tie to this change; remove each
  in the release its row names.

### T-730 — Protect `engine-v*` tags the way `v*` tags are protected
- **Status:** the workflow is ready (2026-12-31); the live ruleset is not changed yet.
- **Why:** the ruleset "Protect release tags" (the repository's rules for tags,
  <https://github.com/saulpatinojr/HCW-NetworkEyes_App/rules/25778333>) matches `refs/tags/v*` only, and `engine-v0.1.6`
  does not start with `v`. `HCW-NetworkEyes_AddOn` pins the engine wheel by a URL that holds the tag and by its sha256, so
  a moved or deleted tag would break it. GitHub's immutable releases setting (on since 2026-12-31) locks the tag of each
  engine release published after that; it does not cover the seven older ones, `engine-v0.1.0` to `engine-v0.1.6`.
- **Done:** the `protect-release-tags` task of `390-repository-admin.yml` now lists both patterns, `refs/tags/v*` and
  `refs/tags/engine-v*`, and `tests/unit/test_repository_admin_required_checks.py` pins them.
- **Open:** run the task once with `apply` ticked (Actions, repository-admin, Run workflow). Run it first without `apply`:
  it should say that it removes nothing and adds only `include: refs/tags/engine-v*`. Then check that the ruleset's page
  shows both patterns. From then on only a repository administrator can create an `engine-v*` tag, as with `v*`.

### T-731 — Move `typescript` off the TypeScript 6 compatibility package once typescript-eslint supports the 7.1 API
- **Status:** Partly done 2026-10-25 — the TypeScript 7 half is finished, the last step is blocked upstream.
  Done: `npm run typecheck` runs TypeScript 7.0.2 (`@typescript/native`, #266) and the project also type-checks under
  7.1.0-beta; `tsconfig.json` follows the TypeScript 7 defaults (`types` listed explicitly, `target` ES2022); the
  Dependabot `typescript` ignore is removed (Dependabot lists only direct, non-aliased dependencies, so it never
  touched either alias: the direct-dependency snapshot in Dependabot's 2026-10-25 npm log, https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/runs/40192853727, has neither); and
  two tripwires now say when to finish: `lib/typescript-toolchain.test.ts` fails, with the finishing steps in its
  message, once the typescript-eslint in `package-lock.json` admits a TypeScript 7.1 peer, and the non-blocking
  `typescript-canary` job in `300-test-codebase.yml` warns when the newest typescript-eslint on the registry does
  (Dependabot bumps only direct dependencies, so the lockfile alone can lag behind). Neither is a guarantee; both
  depend on someone reading a failing test or a warning annotation. Follow-up issue: https://github.com/saulpatinojr/HCW-NetworkEyes_App/issues/291.
  Still open: the compatibility package itself. typescript-eslint 8.72.0 (the newest, 2026-10-25) declares
  `typescript >=4.8.4 <6.1.0`, its issue 10940 is open, and TypeScript 7.1 is only at `7.1.0-beta`; Next.js also
  imports the TypeScript 6 API during `next build`. Nothing in this repository can lift that.
- **Original description** (written before the Dependabot `typescript` ignore was removed by this change; the step
  that names it below is already done): `apps/network-assessment-web` keeps `typescript` as `npm:@typescript/typescript6` because typescript-eslint (inside `eslint-config-next`)
refuses to load against TypeScript 7, which has no programmatic API until 7.1 (typescript-eslint issue 10940 tracks it).
`@typescript/native` supplies `tsc` 7. Open: when a typescript-eslint release lists TypeScript 7.1 or later in its
`typescript` peer range, change `typescript` to the same 7.x as `@typescript/native`, remove `@typescript/native`, the
Dependabot `typescript` ignore in `.github/dependabot.yml`, and `lib/typescript-toolchain.test.ts`, and run `npm run lint`,
`npm run typecheck`, `npm test` and `npm run build`. The `typescript-canary` job in `300-test-codebase.yml` shows how the
newest TypeScript behaves in the meantime.

### T-732 — Migrate the pivot grid to TanStack Table 9
- **Status:** Done 2026-10-25 — `@tanstack/react-table` is 9.3.1. `components/pivot/pivot-grid.tsx` uses `useTable` with
  an explicit, empty `tableFeatures({})` (the grid renders only the core row model), `createColumnHelper<typeof features,
  PivotRow>()` with `columnHelper.columns([...])` so each column keeps its own value type, and `row.getAllCells()`
  (`getVisibleCells` now exists only with the column-visibility feature). The type errors are gone, and so is the
  `react-hooks/incompatible-library` lint warning, because version 9 is React Compiler safe. The grid has no sorting or
  grouping, so there was no such behaviour to carry over; the new `components/pivot/pivot-grid.test.tsx` (jsdom, 9 cases)
  renders the real component and pins headers, row order, totals, cost formatting, the dimension pickers, filters,
  new records and the empty state. The same 9 cases also pass against the old component on 8.21.3. The Dependabot
  major ignore is removed. Browser check done 2026-12-20 (owner decision 2026-12-20: a session does it). The web
  tier ran locally (`next dev`) against a throwaway local PostgreSQL holding only made-up data (one
  `hcw-sample-engagement`, 60 sample findings, a test sign-in session; no real tenant, no secrets, not the owner's
  live app), and a headless browser opened the engagement's Traffic Matrix page. On a desktop window (1440 by 900)
  the pivot grid is right: headers Category, the five severities and Total, four rows, a totals row of 12 per
  severity and 60 overall, no sideways scrolling and no browser console errors. On a phone-sized window (390 by 844)
  the grid itself scrolls inside its own box, but the whole page is wider than the screen (526 pixels against 390),
  because the engagement's side navigation stays beside the content instead of folding away, which squeezes every
  section, the grid included, into a narrow column. That is a page layout point, not a pivot grid one, and no ticket
  exists for it yet. The grid has no sorting or grouping to try.
- **Original description** (the browser check named at its end was done on 2026-12-20, see the status above): `components/pivot/pivot-grid.tsx` uses the TanStack Table 8 API. Under version 9 (Dependabot #226) the type check
reports nine errors: `getCoreRowModel` and `useReactTable` are no longer exported and a generic now needs two type
arguments. `.github/dependabot.yml` ignores the major until then. Open: migrate the component,
remove the ignore, and check the grid in the browser (sorting, grouping, scrolling) because the type check does not
cover behaviour.

### T-735 — Note for deployers: the draw.io route is now protected
- **Status:** Done 2026-12-20 — the note is in `CHANGELOG.md` (the entry "The draw.io MCP route now needs the internal
  bearer"), which is all this repository can do for other people's deployments.
Since ticket #245 the route `/api/drawio-mcp/*` on the web container answers `401` without `Authorization: Bearer <NETWORK_ASSESSMENT_API_TOKEN>`, and the
Python draw.io client sends that header from its own `NETWORK_ASSESSMENT_API_TOKEN`. No new setting exists, so nothing in a deployment has to change
unless it points `NETWORK_ASSESSMENT_DRAWIO_MCP_URL` at the web tier. For such a deployment: the api container must receive `NETWORK_ASSESSMENT_API_TOKEN` (the api already
refuses to start without it in appliance mode) and the web container's `NETWORK_ASSESSMENT_API_TOKEN` must be the same value. This repository cannot check
other people's deployments; the note is in `CHANGELOG.md` for them.

### T-736 — Keep the pinned CI tools current
`300-test-codebase.yml` runs hadolint 2.15.1 and actionlint 1.7.12 as containers pinned by digest, `pip-audit`, `ruff`, `pre-commit`, `uv` and `pyyaml` are pinned to exact versions, and `scripts/ci/local-container-checks.sh` pins the same two digests plus Trivy 0.76.1. Dependabot reads `FROM` lines and action references, not an image named in a `run:` step or a version in a `pip install`, so none of these pins moves by itself. Open: when a new release appears, pull the new tag, copy the digest Docker prints, and change the workflow and the script together (`tests/unit/test_ci_hygiene.py` fails when they differ). Consider moving the two images into a small Dockerfile that Dependabot's docker ecosystem can read, or into a scheduled job that opens an issue when a newer release exists. The apt and apk version pins that `.hadolint.yaml` ignores (DL3008, DL3018) are worth revisiting if the images ever move to a Debian snapshot mirror. `320-release-engine.yml` still runs an unpinned `uv pip install pytest`.

### T-737 — Clear the development-only npm advisories Trivy reports, and the migrator image's development tree
- **Status:** Done 2026-12-20 — the two items left open below are closed. (3) Docker Scout itself has run: in run
  50422953801 of `200` (2026-12-19) the Scout steps for the CLI, API, web and migrator images are green. (4) Base-image
  findings with no fix are handled: pull request #478 added `scripts/ci/check_unfixed_base_findings.sh`, which starts
  each built image and proves it holds none of what the three unfixed Debian 13 findings of today need (the `sqlite3`
  program, `dpkg-source` / `dpkg-dev`, the affected locales). The Scout and Trivy gates still look only at findings
  with a fix, so a new unfixed finding gets the same treatment: a check added to that script.
Found 2026-10-25 with `scripts/ci/local-container-checks.sh trivy-fs` and a Trivy scan of the built images (Trivy 0.76.1, advisory database of that
day): with development dependencies included, `apps/network-assessment-web/package-lock.json` had `brace-expansion` 1.1.18 and 5.0.9 (CVE-2026-102276 and
CVE-2026-102278, High, GHSA-6j4f-fj2g-mc7p and GHSA-qhr7-859c-m2p7; fixed in 1.1.20 and 5.0.11) and `postcss-selector-parser` 6.0.10
(CVE-2026-104844, Medium; fixed in 7.1.6). The web runner image had no finding, but the `migrator` target copied the builder's whole `node_modules`
(526 top-level packages, 1048 MB, every devDependency), so a scan of it reported 19 High findings: 4 for `brace-expansion` and 15 in the Go
standard library and `golang.org/x/text` compiled into `@typescript/typescript-linux-x64/lib/tsc`. `npm audit --omit=dev`, the CI gate, cannot see them,
and the Docker Scout gate in `200-build-images.yml` (fixable critical and high) had not yet run on this image because publishing is off.
Done (branch `ci/migrator-production-only`): the migrator has its own production-only tree. A `migrator-deps` stage in `apps/network-assessment-web/Dockerfile`
installs the Prisma CLI, `@prisma/client` and what they need (35 packages, 243 MB) with `npm ci --omit=dev --ignore-scripts` from a lockfile that
`apps/network-assessment-web/scripts/migrator-lockfile.mjs` cuts out of `package-lock.json` (entries copied as they are, so versions and integrity hashes are the web
app's), then runs Prisma's two install-time jobs explicitly (engine download, client generation); the `migrator` stage copies that tree and no
longer depends on the builder. `prisma` moved from `devDependencies` to `dependencies`; the runner copies only `.prisma` and `@prisma` from the
builder, so it did not change. The two `brace-expansion` `overrides` are gone and the lockfile resolves 1.1.21 and 5.0.12; the full `npm audit` has no
High. The pull-request job `Image Scan (Trivy)` in `300-test-codebase.yml` builds the migrator and runner targets, checks the migrator tree inside the
image and scans both with the digest-pinned Trivy for fixable HIGH and CRITICAL findings and secrets (one narrow suppression in `.trivyignore.yaml`:
the public Azurite key the Azure SDK bundles into the web build); `tests/unit/test_migrator_image.py` and `tests/unit/test_ci_hygiene.py` pin the rest.
Done 2026-10-25: (1) `postcss-selector-parser` (Dependabot alert 46, CVE-2026-104844): an `overrides` entry under `@tailwindcss/typography` lifts it
from 6.0.10 to 7.1.7, a Tailwind compile of a `prose` fixture is byte-identical before and after, `npm audit` (development dependencies included)
reports 0, and `lib/npm-overrides.test.ts` fails if the lockfile resolves an older one; (2) `Image Scan (Trivy)` is among the required checks of the
live `Protect main` ruleset (read back 2026-10-25). Still open:
(3) the first real run of the Docker Scout step in `200-build-images.yml` is the only place Scout itself is exercised, and it cannot be run
without Docker credentials, so Trivy is the proxy; (4) findings in the base image that have no fix are not covered (`--ignore-unfixed`, like the
Scout gate's `only-fixed`) and move with the pinned `node:24-trixie-slim` digest (`node:24-alpine` until 2026-11-07).

### T-738 — Note for deployers: the worker image is retired
Since the owner's decision of 2026-10-27 (`REVIEW.md` R-016, answer `retire`) this repository no longer builds or publishes the `worker` image: `apps/network-assessment-worker` is deleted, a build publishes four images (`cli`, `api`, `web`, `migrator`) and a release gives four version tags. **If your deployment runs a service from the `worker` image (`img-ne-appliance-app:worker-latest`, `worker-sha-<7>` or `worker-<version>`), remove that service; nothing else changes.** The old `worker-` tags stay on Docker Hub, `worker-latest` no longer moves, and the next release's notes say the same (the template is in `310-release-version.yml`). This repository cannot check other people's deployments and notifies no one; the note is in `CHANGELOG.md` for them.
(1) **Done in the workflow, owner decision 2026-12-20: the old `worker-` tags are deleted.** Rather than an owner's hand-deletion on Docker Hub, `370-registry-cleanup.yml` now treats the retired `worker` image as "keep none": its pattern matches every tag whose name starts with `worker-` (sha, `worker-latest` and version tags alike), `RETIRED_KEEP` gives it a retention of 0, and `worker-latest` is no longer protected, so its next real run (weekly, Monday 06:00 UTC, or a manual run with `dry_run` false) deletes them. Its safety rules still hold: a worker tag that shares an image with a tag of another component outside the patterns, or for which Docker Hub lists no digest, is kept and named in the log. A manual run is a dry run unless `dry_run` is set to `false` (its default changed from `"false"` to `"true"` on 2026-12-20), so it lists what would go first. `tests/security/test_publish_workflow_safety.py` and `tests/security/test_release_scripts_behaviour.py` pin the new rule (the second runs the step against a stub Docker Hub). Left for later: once a run reports no worker tags, the `worker` entries can be removed from `370` and the pins with them. Not checked: a real run against Docker Hub; that happens after the merge. (2) The release-notes paragraph about the worker (the bold "There is no `worker` image any more." in the `Create GitHub Release` body of `310-release-version.yml`; since 2026-12-20 its last sentence says the old tags are deleted by the weekly cleanup) is text that goes into every release from now on, and its pins are in `tests/security/test_publish_workflow_safety.py`. Removal trigger: remove the paragraph and its pins after the first release that ships without a worker image has been out for one release cycle. (3) In `apps/network-assessment-web` the two comments that named the worker (`lib/image-update-rules.ts`, the diagram page) were reworded on 2026-10-27, comments only; the one place left is a `worker-latest` row in `lib/image-update-rules.test.ts`, which only tests how a tag is read and stays true.

### T-739 — Harden the build-trigger guard (follow-up to T-738)
- **Status:** Closed as won't do (owner decision 2026-12-20). Limit 1 below is gone anyway: with `REVIEW.md` R-017 the
  CLI image no longer copies the whole build context, so the guard has no exception left and checks every input of
  every image. Limit 2 (a bind mount or a `docker build` in a `run:` step) is accepted as it is.
`tests/security/test_image_build_trigger_covers_copies.py` (added with the `packages/**` build trigger on 2026-10-27) is deliberately narrower than it could be. Known limits: (1) the CLI image's `COPY . .` (last stage of the root `Dockerfile`) is on the guard's allow-list, so a NEW top-level directory of code that the path filter of `200-build-images.yml` does not name, and that no explicit `COPY` names, would start no build and would not be found; (2) the guard recognises only `docker/build-push-action` steps in the workflow and `COPY`/`ADD` in a Dockerfile, so a `RUN --mount=type=bind,source=...` in a Dockerfile, or a `run: docker buildx build ...` step in the workflow, would escape it. Suggested hardening: every tracked top-level path must be covered by the filter, excluded by `.dockerignore`, or listed in a small written "does not change the image" list (README.md, LICENSE, NOTICE, docker-compose.yml, docs/ and so on, each with its reason); and the test refuses `--mount=type=bind` in the Dockerfiles and a `docker build` or `docker buildx build` command in a `run:` step. Not built now on purpose: it would fail on every new top-level file until its author classifies it, which is noisy, and the narrower guard already closes the gap that was found (a `COPY` the filter lacks). Narrowing the whole-context copy (`REVIEW.md` R-017) would remove limit 1.

### T-740 — Two follow-ups left open by the 2026-11-04 security clean-up
- **Status:** Done 2026-11-04 — both halves, (1) and (2) below, are done (issue #346); this line was added on 2026-12-20.
Found 2026-11-04 while closing issue #340 (draw.io 32.6.9) and Dependabot's failed `minimatch` security update. Tracked in issue #346.
(1) **Done 2026-11-04 (issue #346): the two advisory databases now agree, and `npm audit` reports nothing.** When this was written earlier
the same day, `minimatch` 3.1.5 under `eslint-config-next` was reported by `npm audit` (5 moderate findings, all this one copy and the plugins
above it) because the databases disagreed: GitHub's advisory GHSA-g3hv-75wg-m249 (a crafted glob pattern can use excessive CPU) listed
">= 7.0.0, < 11.0.1", which excludes 3.x, while the npm registry's copy that `npm audit` reads (`/-/npm/v1/security/advisories/bulk`) said
"< 11.0.1". Read again at 2026-11-04 21:30 UTC, the registry's copy says ">= 7.0.0 <11.0.1" too (GitHub's advisory was updated at 16:50 UTC),
`npm audit --json` on a fresh `npm ci` reports 0 findings, Dependabot alert 121 is withdrawn and no npm alert is open. The 3.x copy itself
stays, and it cannot be lifted: eslint-plugin-import 2.32.0, eslint-plugin-jsx-a11y 6.10.2 and eslint-plugin-react 7.37.5 (the newest of each
on 2026-11-04; `eslint-config-next` 16.4.5 and the 16.5 canary require the same three) need `minimatch@^3.1.2` and call it as a function
(`lib/rules/order.js:510` in -import, `lib/util/mayHaveAccessibleLabel.js:75` in -jsx-a11y, `lib/rules/jsx-pascal-case.js:66` in -react) and
through `makeRe` (`lib/rules/no-internal-modules.js:51` in -import); minimatch 11's CommonJS export is an object with neither, so an override
would break those rules. Risk: development-only (no image ships it); the patterns it reads are this repository's own lint configuration.
`lib/npm-overrides.test.ts` allows only this one 3.x path and, since this closed, also fails if that copy ever drops below 3.1.4 (the 3.x
advisories GHSA-3ppc-4f35-3m26, GHSA-7r86-cg39-jmmj and GHSA-23c5-xmqv-rm74 end there). The copy goes away on its own when those plugins
move off minimatch 3; nothing here needs doing for that.
(2) **Done 2026-11-04 (issue #346) and proven on `main`.** The two `actions/checkout` steps in `200-build-images.yml` (the
`build-images` and `build-web` jobs) and the two in `320-release-engine.yml` set `persist-credentials: false` (#347, merged as `e23ce4b`), so
no checkout in any workflow leaves `GITHUB_TOKEN` in `.git/config` (zizmor `artipacked`). None of those jobs uses git with the token: the image
builds use the checked-out files as their build context, and `320`'s release upload passes `GH_TOKEN` to `gh`. `tests/unit/test_ci_hygiene.py`
checks every checkout in every workflow. The proof: the `200` run that the merge started, run 41897552511, completed with `build-images` (CLI
and API), `build-web` and `tag-images` all successful. `320` runs only on an `engine-v*` tag, so its first exercise is the next engine release.

### T-741 — The Scout gate refused every build on main for a Debian security update no base digest carried
- **Status:** Done 2026-11-04. **What happened:** the `200 · Build Container Images` run on `main` at 506cacbf
  (run 41963906936, 2026-11-05 03:52 UTC) failed both `build-images` jobs (CLI and API) at the Docker Scout step on
  one fixable HIGH, CVE-2026-109518 in `libapt-pkg7.0` 3.0.3 (Debian 13.7; DSA-6607-1; fixed in 3.0.4, published
  to `trixie-security` only; an on-path attacker who controls a mirror or proxy can make apt install an unverified
  package). The commit that started the run touched only a test file, `TODO.md` and `CHANGELOG.md`, so the finding
  came from the base image layer, not from anything this repository installs. `build-web` passed and
  `tag-images` was skipped, so no tag moved and nothing was published from that commit. **Why the documented fix
  could not work:** T-702 and `CLAUDE.md` said a Scout finding on a base package is fixed by Dependabot's digest
  bump, never by an upgrade in the Dockerfile. Checked on 2026-11-04 by running the images: the newest
  `python:3.14-slim` (index digest `930e1abb…`, built 2026-10-28, Python 3.14.10) and the newest
  `debian:trixie-slim` (built 2026-10-27) both still ship apt 3.0.3; `apt-cache policy` inside the new image shows
  3.0.4 only from `deb.debian.org/debian-security trixie-security`. The official image is rebuilt on Debian's
  schedule, not on a DSA, so a digest bump could not clear the gate and every push to `main` would have stayed
  unpublished until that rebuild. **The fix:** every shipped final stage applies the distribution's security
  updates before its own packages (`apt-get upgrade -y --no-install-recommends` in the CLI and API images,
  `apk upgrade --no-cache` in the web image's `migrator` and `runner` stages; the build-only `final-lab` stage is
  never pushed or scanned and is unchanged), the `python:3.14-slim` digest moves to the current one, and the
  reasons in `CLAUDE.md`, `.hadolint.yaml` and the Dockerfiles say so. `tests/unit/test_ci_hygiene.py` now fails
  if a shipped stage drops the upgrade, so the T-702 decision cannot drift back without a reviewed change. What
  this costs: the image is the pinned base plus that day's security updates, so two builds of one commit can
  differ in base packages; `.hadolint.yaml` already records that the images are not reproducible for the same
  reason (the packages on top are unpinned), and the Scout gate at every build is the control. The same remedy
  cleared the same kind of failure in 2026-08 (the OpenSSL release; the `[Unreleased]` entry "Cleared the Docker
  Scout CVE gate" in `CHANGELOG.md`) before T-702 removed it. Dependabot's weekly digest bump stays: it keeps the base layer itself
  current, so the upgrade step has less to do. **Found on the way:** the root `.dockerignore` did not exclude
  `node_modules`, so a local CLI build from a developer tree that had run `npm ci` shipped the whole web tier's
  `node_modules` (Windows binaries included) through the root Dockerfile's `COPY . .`, and the local Scout scan
  flagged Go module packages inside it that the published image never had (CI builds from a clean checkout). It
  now excludes `**/node_modules/` and `**/.next/`.
- **Amended 2026-11-07: the web image moved off Alpine, and every image is now Debian 13 "trixie".** The same gate
  then refused the web image: `200 · Build Container Images` failed `build-web` at the Docker Scout step on `main`
  in run 42162544462 (2026-11-06, at 9a90addc) and run 42346971213 (2026-11-07, at 55b68fdc), both on one fixable
  HIGH, CVE-2026-107891 in Alpine's `musl` 1.2.6-r3 (`pkg:apk/alpine/musl@1.2.6-r3`, Alpine 3.24.4; Scout names
  1.2.6-r6 as the fix). The CLI and API jobs passed and `tag-images` was skipped, so nothing was published from
  either commit. The fixed build was only in Alpine edge, not in the v3.24 branch the image runs, so neither the
  `apk upgrade` above nor a digest bump could clear it. **The fix (owner decision: one distribution, no mixed
  environments):** all six stages of `apps/network-assessment-web/Dockerfile` move from `node:24-alpine` to
  `node:24-trixie-slim@sha256:0820eaa8…` (Node 24.22.2, built 2026-11-05), and the Python images' `FROM` lines
  name the Debian release, `python:3.14.10-slim-trixie@sha256:af8a5aa1…` (built 2026-11-05; the same digest
  `python:3.14-slim` resolved to that day). The `migrator` and `runner` stages run the same `apt-get upgrade` the
  Python final stages run (retries off, `--error-on=any`, `PUBLISH_CACHE_BUST`); `libc6-compat` is gone (Debian is
  glibc); the user keeps uid 1001, now made with `groupadd`/`useradd` and given the primary group `nodejs`
  (gid 1001) explicitly; the build-only
  `drawio-webapp` stage installs `curl`, `ca-certificates` and `unzip` because the slim base has no busybox; the
  runner installs nothing (`libssl3t64`, which Prisma's engines load, is in the base, and the HEALTHCHECK uses
  `node`). The deps, builder and migrator-deps stages now fail the build unless Prisma fetched the
  `debian-openssl-3.0.x` engines. `.hadolint.yaml` drops the DL3018 (apk) ignore, and
  `tests/unit/test_ci_hygiene.py` now fails on any base that is not a `-trixie` node or python image and on any
  `apk` in a `RUN`. **Not checked here:** no image was built and hadolint was not run in the session that made the
  change (no Docker daemon, and downloading linters was refused); the pull request's `Dockerfile Lint (hadolint)`
  and `Image Scan (Trivy)` jobs and the next `200` run on `main` are the proof.

### T-742 — Web image hardening follow-ups from the Debian trixie review (issue #358)
- **Status:** Done 2026-11-08 (issue #358). Three small things found by the container review of the move to Debian
  trixie (#357); none was new in #357.
- **(1) The web runner's files belong to root.** They were copied with `--chown=nextjs:nodejs`, and the Prisma
  folders were handed over with `chown -R`, so the app's user (uid 1001) owned them. An owner can always `chmod` its
  own files, so the `chmod 444/555` on the draw.io editor did not stop it, and it could rewrite the Prisma query
  engine or the server code. Now every `COPY` into the `runner` stage of `apps/network-assessment-web/Dockerfile`
  has no `--chown`, so the files stay owned by root and readable by everyone. The one place the server writes at run
  time, `app/.next/cache` (the image optimizer, `next/image` on the report page, and the fetch cache), is created
  empty and owned by uid 1001. There are no ISR pages, so nothing is regenerated into `app/.next/server`; if one is
  ever added, Next.js 16 logs `Failed to update prerender cache` and keeps serving (read in
  `next/dist/server/lib/incremental-cache/index.js`). `tests/unit/test_migrator_image.py` fails on a `--chown` in
  the runner or any `chown` but that cache; the `Image Scan (Trivy)` job gains a step that runs the built runner as
  uid 1001 and fails if uid 1001 owns anything under `/app` but the cache, if anything there is group- or
  world-writable, or if the cache is not writable or the served files not readable.
- **(2) The lockfile marks the musl builds again.** `package-lock.json` had lost the `libc` fields (npm 10 drops
  them on rewrite), so `npm ci` on Debian installed `@img/sharp-linuxmusl-x64`, `@img/sharp-libvips-linuxmusl-x64`
  and `@next/swc-linux-x64-musl` beside the glibc builds. Regenerated with npm 11.21.2: the 125 entries that carry
  `os`/`cpu` were removed and `npm install --package-lock-only --ignore-scripts --legacy-peer-deps` fetched them
  again at the versions their parents pin. No package was added or removed and no version or integrity hash
  changed; 48 entries gained `libc` (`["musl"]` or `["glibc"]`) and npm 11 changed five dev flags (`@types/react`,
  `csstype`, `react-is`, `typescript`, `undici`). `react-is` is a required peer of `recharts`, which the charts use
  at run time, so marking it dev would have dropped it from `npm audit --omit=dev` while the image still ships it;
  it is now declared in `dependencies` (`^16.13.1`, the version already locked). `undici` is only an optional peer
  of `openai` and nothing in the app imports it. A fresh `npm ci` on a glibc
  host went from 703 to 695 packages, and `node_modules/@img` and `node_modules/@next` no longer hold a musl
  build. `tests/unit/test_migrator_image.py` fails if an x64/arm64 musl entry loses `libc: ["musl"]`. Same method
  next time (a plain `npm install --package-lock-only` keeps existing entries and adds nothing).
- **(1b) The build's own output is not writable by others.** The first CI run of the new Image Scan step found
  files under `.next/server` that `npm run build` wrote group- and world-writable; owned by root they were still
  writable by uid 1001. The builder now runs `chmod -R go-w` on every path the runner copies from it, in the build
  layer, and `tests/unit/test_migrator_image.py` checks that every such path is covered.
- **(3) Dependabot does not offer Python 3.15 for the CLI and API images.** The docker entry of
  `.github/dependabot.yml` ignores semver-minor and -major updates of `python`: CI tests 3.14 only (the required
  check is `Unit Tests (Python 3.14)`, `requires-python >= 3.14`, ruff `py314`), so a 3.15 base would ship code no
  check has run. Patch updates (3.14.x) and digest bumps still come. To move to 3.15: add it to CI, move the `FROM`
  lines by hand, then delete the rule. **Done 2026-11-12 (T-743):** CI tests 3.15, the `FROM` lines are
  `python:3.15.2-slim-trixie`, and the rule now holds the images on 3.15 for the next minor to be moved the same way.
- **Checked without Docker:** `next build` on the new lockfile, its standalone output (whose `@img` holds only the
  glibc `sharp-linux-x64` and `sharp-libvips-linux-x64`) laid out as the runner does, owned by root, with an empty
  `.next/cache` owned by an unprivileged user, and the server run as that user: `/auth/signin` answered 200, the image
  optimizer answered 200 and wrote under `.next/cache/images`, `/api/health` answered 503 (no database, as expected),
  and the user's `touch` and `chmod` on `server.js` and `node_modules` were refused.
- **Not checked here:** no Docker daemon in the session, so no image was built; hadolint and actionlint could not
  be downloaded. The pull request's `Dockerfile Lint (hadolint)`, `Workflow Lint (actionlint)` and
  `Image Scan (Trivy)` jobs are the proof, and the web tier was not started against the built image.

### T-743 — Node.js 26 and Python 3.15, the HCW runtime floors (HCW-HybridCloudWorks#1707)
- **Status:** Done 2026-11-12 (and (6) to (9) on 2026-11-13, (4), (5), (10) and (11) on 2026-11-14). The HCW website's
  version floors (`scripts/version-floors.json` in saulpatinojr/HCW-HybridCloudWorks, issue 1707 there) ask for the
  newest Node.js LTS line (26, floor 26.11.0) and the newest Python line (3.15, floor 3.15.2, the line's newest patch,
  since the owner's decision of 2026-11-14; it was 3.15.0 under the earlier N-2 rule). This repository ran Node.js 24 in
  the web image and Python 3.14 everywhere.
- **(1) Node.js 26.** The six `FROM` lines of `apps/network-assessment-web/Dockerfile` are
  `node:26-trixie-slim@sha256:e6bedef2…` (Node 26.13.1, built 2026-11-11, Node's security release of that day; the
  26.13.0 digest the HCW MigrateOrchestrator images pinned predates it). The two test jobs that run `npm` and `npx`
  on the runner (`web` and `typescript-canary` in `300-test-codebase.yml`) now choose Node.js 26 with
  `actions/setup-node` (pinned to the commit of its v7.1.0 tag, the pin the website uses) instead of taking the
  runner's own 24.22.2; setup-node's own cache is off, because both jobs already cache `~/.npm`. `build-web` in
  `200-build-images.yml` keeps the runner's own node on purpose, with a comment: its `npm audit` only reads the
  lockfile, and the job holds an OIDC token, so it installs nothing on the runner.
- **(2) Python 3.15.** The `FROM` lines of the root and API Dockerfiles are
  `python:3.15.2-slim-trixie@sha256:65a65fc7…` (built 2026-11-05; the digest the website's lab image uses). Every
  single-version Python job in `300` and `320` uses 3.15, and the two read-only jobs that ran `python3` on the runner
  without choosing a version (`secret-scan` and `image-scan` in `300`) now choose 3.15 with `actions/setup-python`.
  `tag-images` in `200` and `admin` in `390` keep the runner's own python3 on purpose, with a comment: their scripts
  are standard library only, and they hold an OIDC token or the App key, so they install nothing on the runner. The
  Dependabot rule that held the images on 3.14 now holds them on 3.15 instead (T-742 (3)): the next minor, 3.16, is
  moved by hand the same way, as Node majors are.
- **(3) The lock.** Three locked packages had no wheel for 3.15 and newer releases do: `httptools` 0.8.0 → 0.9.0,
  `markupsafe` 3.0.3 → 3.0.4 and `uvloop` 0.22.1 → 0.23.0 (`uv lock --upgrade-package`, nothing else moved).
  **PyYAML 6.0.3 has no 3.15 wheel and no newer release** (yaml/pyyaml#951 and #981, read 2026-11-12). The two
  Python Dockerfiles and the `Python Lockfile Consistency` job therefore install the hash-checked `build` group first
  and build PyYAML from its hash-checked source archive with it (`--no-build-isolation-package pyyaml`), as plain
  Python (`PYYAML_FORCE_LIBYAML=0`; the builder stages have no C compiler and no code here imports `yaml.CLoader`).
  Remove both once a PyYAML release ships cp315 wheels.
  **Done 2026-11-23: the source build is removed.** PyYAML 6.0.4 (on PyPI since 2026-11-20) ships a wheel (a
  ready-built package file) for Python 3.15, so `pyproject.toml` asks for `pyyaml>=6.0.4`, `uv.lock` records 6.0.4
  with its wheels, and the two Dockerfiles and the `Python Lockfile Consistency` job are back to the commands they
  ran before 2026-11-12: every package installs as a hash-checked wheel, and the `build` group goes in afterwards,
  only for this repository's own two packages. The `build` group itself stays; it predates this workaround (T-702).
  The `pip install "pyyaml==6.0.4"` step of the `Repository Guardrails` job moved with the lock. The image file is
  `pyyaml-6.0.4-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`, sha256
  `c57e4092…7d69963`, the same in `uv.lock` and in PyPI's own listing (<https://pypi.org/pypi/PyYAML/6.0.4/json>).
  One thing differs from the source build: the wheel includes PyYAML's optional C extension (`yaml._yaml`, with
  libyaml built into it; it needs only the C library the image already has), where the source build was plain
  Python. The plain-Python build was chosen only because the builder stages have no C compiler, not because the C
  extension was unwanted, and every image before 2026-11-12 (Python 3.14, PyYAML 6.0.3 from its wheel) shipped the
  same extension. No code here names `CLoader`, `CSafeLoader` or `yaml.__with_libyaml__`; `yaml.safe_load` and
  `yaml.safe_dump` use the Python loader either way, so behaviour does not change.
- **(4) Done 2026-11-14: drop Python 3.14.** On 2026-11-14 the owner decided that every HCW Python repository
  requires Python 3.15.2, the latest stable 3.15 release. The owner first removed `Unit Tests (Python 3.14)` from the
  "Protect main" ruleset on its settings page (a pull request waits for a required check that never comes, and `390`
  runs from `main` only, whose list still named it); read back at 12:45 UTC, the ruleset requires
  `Unit Tests (Python 3.15)` and no 3.14 check. Then pull request #401 merged: `requires-python` is `>=3.15.2,<3.16` in
  both `pyproject.toml` files, ruff's target is `py315`, ty's version `3.15`, the unit-test matrix is `3.15` only, and
  `Unit Tests (Python 3.14)` has left `REQUIRED_CHECKS` in `390-repository-admin.yml`, its test and
  `BELOW_FLOOR_ALLOWED` in `tests/security/test_workflow_runtime_setup.py` (now empty). Before this, the unit tests ran
  on both 3.14 and 3.15 because the 3.14 check was required and renaming it would have blocked every pull request;
  `Unit Tests (Python 3.15)` was added to `REQUIRED_CHECKS` and applied first for that reason.
- **(5) Done 2026-11-14: two small follow-ups.** (a) The lab stage of the root `Dockerfile` no longer hard-codes
  `PYTHONPATH=/install-lab/lib/python3.15/site-packages`: the same `RUN` asks the image's Python for the prefix's
  `purelib` and `platlib` folders (`sysconfig.get_path(..., vars={"base": "/install-lab", "platbase": "/install-lab"})`,
  the layout uv's `--prefix` follows) and runs the boundary proof with that path, so the next Python minor changes only
  the `FROM` lines. A wrong path fails the build, because the engine module is then not found either.
  `test_the_lab_builder_asks_python_for_the_prefix_site_packages` in `tests/security/test_lab_boundary.py` fails if a
  `python3.N` path comes back, and the Dependabot comment that listed the path as a hand step is updated. No other stage
  or test named the path: the lab final stage copies the prefix to `/usr/local`, which carries no version. (b) npm 11
  warned that four install scripts were not covered by `allowScripts` (npm 12 blocks such undecided scripts; npm 11.20
  and 11.21 warn and run them). Read from the lockfile's tarballs (integrity
  hashes matched): `@prisma/engines` 6.19.3 postinstall downloads the Prisma schema engine and query engine for the
  platform (allowed: the deps stage's `test -f` and the migrator need them); `@prisma/client` 6.19.3 postinstall writes
  placeholder client files and runs `prisma generate` (allowed: the `web` job's type check and tests use the generated
  client and run no generate of their own); `prisma` 6.19.3 preinstall only refuses Node.js older than 18.18 (denied);
  `unrs-resolver` 1.12.2 postinstall (napi-postinstall) only downloads the native binding from the registry, outside
  the lockfile, when the platform package is missing (denied: npm installs `@unrs/resolver-binding-linux-x64-gnu` from
  the lockfile, and eslint loads it). Entries were written by `npm install-scripts approve --no-allow-scripts-pin` and
  `npm install-scripts deny` (name-only, so a Prisma bump keeps them; `package-lock.json` did not change), and
  `apps/network-assessment-web/lib/install-scripts.test.ts` pins the four and fails on a newly locked package with an
  undecided install script. `apps/network-assessment-web/.npmrc` sets `strict-allow-scripts=true`, so with npm 11.20
  an undecided script fails `npm ci` here now, before any script runs (ESTRICTALLOWSCRIPTS; checked by removing an
  entry), and the CI `web` and canary jobs and the image's deps stage all read that file. The approvals stay name-only
  on purpose: with strict mode, a pinned approval that no longer matches fails `npm ci`, so every Prisma bump from
  Dependabot would go red until re-approved, while the lockfile's integrity hashes already pin the code, a bump arrives
  as a reviewed pull request, strict mode blocks any new package's script, and a pin would not cover the engine binary
  `@prisma/engines` downloads. Dependabot's npm updater runs `npm install --package-lock-only --ignore-scripts`, which
  strict mode does not affect (checked locally with npm 11.20). With all four denied, the engines were not fetched and `npm run typecheck` failed on the
  missing generated client, which is why the two Prisma ones stay allowed. The migrator needs no entry: its `npm ci`
  runs with `--ignore-scripts` (seen with npm 11.20 to override `allowScripts`; npm's docs do not state it), its cut-out
  `package.json` carries none, its folder gets no `.npmrc`, and it runs
  the engine download and `prisma generate` itself.
- **(6) Done 2026-11-13: the runtime test and one ruff version.** `tests/security/test_workflow_runtime_setup.py`, a
  copy of the NetworkEyes lab build's test with the same logic, fails any workflow step that runs `node`, `npm`, `npx`,
  `python`, `pip` or `uv` before a set-up step that is sure to have run, or a set-up step that asks for less than the
  floor. It found two gaps, both fixed: `verify` in `310` ran `python3` through `scripts/ci/find_release_image.sh`
  with no set-up step (now Python 3.15), and the set-up step of `secret-scan` in `300` lacked the `if: always()` of the
  summary step that uses it. The deliberate exceptions in (1) and (2) are listed in the test, each with its reason
  (the 3.14 leg of (4) was listed too until (4) removed it on 2026-11-14). ruff now agrees everywhere at 0.17.4
  (`pyproject.toml` floor, `uv.lock`, the `Lint & Format` job and the pre-commit hook; it had been 0.17.2, 0.17.3,
  0.17.1 and 0.15.10).
- **(7) Done 2026-11-13: the runtime test reads more command forms.** It now also counts `nohup`, `stdbuf`, `timeout`
  with its duration and a `--` after a wrapper's options (the website copy's list), the script of `bash -c` / `sh -c`
  run on the runner (not one handed to a container), `yarn`, `pnpm`, `pytest` and `pipx`, and it no longer mistakes
  `$((1<<k))` for a heredoc, misses a `<<\EOF` heredoc, or loses its place after a `$'...'` string holding `\'`. After
  review it also reads a `-c` script's last word and options after `-c`, reads a double-quoted `-c` script both ways,
  lets a set-up step under `a` cover a step under `a && b`, and reads a long run of wrapper options in one way only (a
  long `stdbuf -oL ...` or `sudo -uuu ...` line used to take seconds or hang). Nothing new was found in this
  repository's workflows. This file is the Python copy the other HCW Python repositories copy from, and its logic
  matches the website's JavaScript copy. Item (8) adds the `pipx` check.
- **(8) Done 2026-11-13: `pipx` must choose its Python, and two tighter readings.** A step that runs `pipx` must pass
  `--python` or set `PIPX_DEFAULT_PYTHON` (in front of the command, or in the step's, job's or workflow's `env:`),
  because the runner image installs pipx with its own python3; `PIPX_ALLOWED` (empty) holds deliberate exceptions. The
  `&&` cover rule no longer splits a later condition that has its own top-level `||`, and `bash -c node x.js` (an
  unquoted script) is read. Made the same way in the website's JavaScript copy. Nothing new was found in this
  repository's workflows.
- **(9) Done 2026-11-13: the workflow uv pins follow the images to 0.13.8, and a test ties them.** Dependabot moved
  the uv stage of the root and API Dockerfiles to 0.13.8 (#385) but left `uv==0.13.7` in `300` and `320`. Both
  workflows now pin 0.13.8, and `test_workflow_uv_pins_match_the_dockerfile_uv_stage` in
  `tests/unit/test_ci_hygiene.py` fails when a workflow's `uv==` (or a `ghcr.io/astral-sh/uv:` version it names)
  differs from the Dockerfiles' uv stage. The engine wheel is byte-identical under 0.13.7 and 0.13.8 with the same
  `SOURCE_DATE_EPOCH`.
- **(10) Done 2026-11-14: round 3 of the runtime test.** The eighteen gaps listed in the third review
  (HCW-HybridCloudWorks#1707, comment 6848049164) are closed here and in the website's JavaScript copy alike:
  quoted command names, `eval`, a runtime run through `sudo` (sudo's `secure_path` finds the runner's own),
  `shell: python` and `defaults.run.shell`, the outer reading of a double-quoted `-c` script, `unset`, `export -n`,
  `sudo -i` with `-E`, bare interpreter names, `/usr/local/bin`, `..` after `$pythonLocation`, globs, escapes and `~`,
  `${{ env.X }}` read level by level and `${{ env.pythonLocation }}` kept as setup-python's own; and the line reader
  now decodes quoted values, drops a matrix entry's comment, ends a block value at a less-indented comment, reads
  `3.10` as `3.1` as GitHub does, and stops on forms it cannot read. Nothing new was found in this repository's
  workflows, or in those of the eight other HCW repositories. A pre-pull-request review then found eight more gaps, now
  closed in both copies too: a quoted `"NAME=..."` after `env` or `sudo`, a `PATH=` other than the job's own after
  `sudo env`, YAML anchors, aliases and tags, an unset `pythonLocation`, more quoting forms and names that end at an
  operator, a clearer failure message for sudo, a step `shell:` run through sudo, and two very slow inputs.
  HCW-MigrateOrchestrator_App's copy is ported next.
- **(11) Done 2026-11-14: round 5 of the runtime test, the last planned round.** A step whose `shell:` is there but
  empty (`shell:`, `~`, `null`, `Null`, `NULL`, a comment alone, `''`, `""`) now falls back to the job's
  `defaults.run.shell`, else the workflow's, as the runner does (actions/runner
  `src/Runner.Worker/Handlers/ScriptHandler.cs`, lines 70-79 at commit 8cfa1049), in the set-up check, a job's
  `${{ matrix.shell }}` default and the pipx check alike; before, it read as the runner's default shell, so a
  `sudo python3 {0}` default went unreported. A job's own `defaults.run.shell: ''` still counts as its own empty
  shell, while a null one now uses the workflow's, as the website's copy already read it. The line reader now reads a
  value that is only a comment as empty, as YAML does. The same five tests are in the website's JavaScript copy, and
  the two copies agree on 94,952 generated cases; no HCW workflow has an empty step `shell:`, and no workflow's result
  changed. Owner decision 2026-11-14: round five is the last planned round. After it, this check changes only when
  (1) a real HCW workflow trips it or would get past it, or (2) a reviewer shows a way past it that a workflow could
  plausibly be written with. Any other edge case a reviewer raises is added to the known-limits list in this header,
  not to a new round (the "Known limits" paragraph of the test file's header). The seven other copies are ported
  after this and the website's change merge.
- **Not checked here:** no image was built (no Docker daemon in the session that made the change). The Python tests and
  the install of each image's dependency set ran on CPython 3.15.2; the web checks ran on Node.js 26. The pull
  request's `Docker Build Smoke Test`, `Lab Boundary Image` and `Image Scan (Trivy)` jobs and the next `200` run on
  `main` are the proof for the images.

### T-744 — The web image checks the Prisma engines it downloads against recorded fingerprints
- **Status:** Done 2026-11-14 (owner decision of that day, "pin the Prisma engines").
- **Why.** `@prisma/engines` 6.19.3's install script (and the explicit
  `node node_modules/@prisma/engines/scripts/postinstall.js` of the `migrator-deps` stage) downloads the query engine
  library and the schema engine for the platform from `binaries.prisma.sh` (or `PRISMA_ENGINES_MIRROR`), at the engine
  commit `@prisma/engines-version` names, and checks them against `.sha256` files served by the same host. That
  catches corruption, not substitution, and `package-lock.json` pins the npm tarballs, not these downloads. The
  `allowScripts` approvals of T-743 (5) stay name-only for the same reason: they could not cover the downloads either.
- **What.** `apps/network-assessment-web/prisma-engines.sha256` (`sha256sum -c` format, with the `@prisma/engines`
  version, engine commit and binary target in comment lines) records the two engines of `debian-openssl-3.0.x`, the
  only target the images build. `scripts/check-prisma-engines.sh` (POSIX sh and coreutils only, so no code from
  `node_modules` takes part) runs `sha256sum -c --strict` in `node_modules/@prisma/engines`, then checks every other
  Prisma engine file under `node_modules` against the fingerprint for its name, and fails on a file whose name the
  list does not hold. The `deps` stage runs it after `npm ci`, the `builder` after `prisma generate` (the runner copies
  the builder's `.prisma` and `@prisma`), and `migrator-deps` after its `prisma generate`; each replaces a `test -f`
  presence check (the `.prisma/client` presence tests stay). Engine files seen in the stages: `@prisma/engines/`
  `libquery_engine-debian-openssl-3.0.x.so.node` and `schema-engine-debian-openssl-3.0.x`, and after
  `prisma generate` copies of the query engine in `.prisma/client/` and in `prisma/` (the CLI package).
  `tests/unit/test_migrator_image.py` pins the wiring; `lib/prisma-engines.test.ts` fails when the file names another
  `@prisma/engines` version or engine commit than `package-lock.json`.
- **After a Prisma update** (a Dependabot pull request that moves `@prisma/engines`), from
  `apps/network-assessment-web`, in bash or PowerShell, and commit the file to the same branch:
  `node scripts/prisma-engine-hashes.mjs --write`. The script reads the version and engine commit from
  `package-lock.json` (no install needed), downloads both engines from `binaries.prisma.sh` itself (never from a
  mirror), checks each against the published `.gz.sha256` and `.sha256`, and, where `npm ci` installed the same engine
  in `node_modules`, against that file too; any disagreement stops it and nothing is written. `--check` only compares.
  The new fingerprints are reviewed in the pull request like any other change.
- **Limits.** The fingerprints are taken from Prisma's host when recorded (trust on first use): the check stops a
  later substitution (a changed mirror, host or download), not a bad file already published at recording time. An
  arm64 image would fetch `linux-arm64-openssl-3.0.x` and need its own lines (the test pins one target today).
- **Checked here (2026-11-14):** the two engines downloaded from `binaries.prisma.sh` for commit
  `c2990dca591cba766e3b7ef5d9e8a84796e47ab7` match the published `.sha256` and `.gz.sha256` files and a local
  `npm ci` on Node.js 26.13.1; locally built `deps` (with the builder's `prisma generate` added in a scratch copy) and
  `migrator-deps` stages printed the same hashes for every engine file and passed the check; a scratch copy with one
  wrong fingerprint failed the `migrator-deps` build. The full `builder`, `migrator` and `runner` targets were not
  built here (disk space); the pull request's `Image Scan (Trivy)` job builds the `migrator` and `runner` targets
  (and with them `deps`, `builder` and `migrator-deps`).

### T-745 — The migrator's files belong to root, and `prisma migrate deploy` is proven with them (issue #367)
- **Status:** Done 2026-11-16 (issue #367, found by the review of #366, which did the same for the runner in T-742 (1)).
- **Why.** The `migrator` stage of `apps/network-assessment-web/Dockerfile` copied `prisma/` and `node_modules` with
  `--chown=nextjs:nodejs`, so the migrator's user (uid 1001) owned the Prisma CLI, its engines, the migrations and the
  `prisma/` folder, and, owning that folder, could replace the root-owned `prisma/migrate.sh` in it. Low severity (the
  container runs once and exits, and code running in it already holds the database-owner connection string), but
  nothing recorded a reason for it, so it was an oversight left by issue 358.
- **What.** Both `COPY` lines lose `--chown`: every file in the migrator stays owned by root and readable by everyone.
  `prisma migrate deploy` and `prisma/seed-local-admin.js` only read these files, so nothing else changed and there is
  no writable exception (the runner keeps its one, `app/.next/cache`). The `Image Scan (Trivy)` job of
  `300-test-codebase.yml` gains two steps (no new job, so no new required check): one runs the built migrator as
  uid 1001 and fails if it owns anything under `/app`, if anything there is group- or world-writable, or if it can
  write `prisma/`, `prisma/migrate.sh`, the migrations or the engines; the other starts a throwaway PostgreSQL 16
  (`postgres:16.16-trixie`, pinned by digest in the job's `MIGRATE_TEST_POSTGRES_IMAGE`; Dependabot does not read it)
  on an internal Docker network, runs the image's own command (`prisma/migrate.sh`) as uid 1001 with a read-only root
  file system, checks that every migration directory is recorded as applied, runs `prisma migrate deploy` again
  (nothing pending) and reads the migrated database with the migrator's Prisma client. `tests/unit/test_migrator_image.py`
  fails on a `--chown` or `chown` in the migrator stage; `tests/unit/test_ci_hygiene.py` pins both steps.
- **The `undici` note of the issue.** The issue said npm 11 marks `undici` as a development package, so
  `npm audit --omit=dev` would not cover it. That was true of the lockfile #366 wrote (2026-11-08), but Dependabot's
  rewrite of the same day (#373) dropped the flag, and on 2026-11-16 `package-lock.json` lists `undici` 8.12.3 without
  `dev`, so `npm audit --omit=dev` covers it again. It is still only an optional peer of `openai` and a dependency of
  `jsdom` (development), nothing in the app imports it, and the built runner holds no `undici` folder. The flag flips
  with the npm that writes the lockfile; if the app ever imports `undici`, declare it in `dependencies` (as was done
  for `react-is`) so the flag stops mattering.
- **Checked here (2026-11-16):** both targets built locally (Docker, with the session's proxy certificate added to a
  scratch copy of the Dockerfile only, so its downloads could pass; nothing of that copy is committed); the four check
  steps of `Image Scan (Trivy)`, copied out of the workflow, passed against them (17 of 17 migrations applied, a second
  run found nothing pending, the client read the database); the new ownership step failed (as it should) against the
  migrator built from the old Dockerfile, listing 4,978 paths. Trivy itself could not run here (its database download
  failed on the session's proxy certificate); the pull request's job runs it.

### T-746 — The engine wheel ships with build provenance (owner decision 2026-11-23)
- **Status:** Deferred (owner decision 2026-12-20). The workflow change was done on 2026-11-24. Its proof, the steps
  under "Open, at the next engine release" below, waits for the next real engine change: no `engine-v*` release is cut
  only to prove it. Until then nothing here is open work.
- **Why.** Provenance is a signed statement of where a file was built. The images are signed in the registry by
  `200-build-images.yml`, but the engine wheel had none, and `HCW-NetworkEyes_AddOn` installs that wheel from the
  release page. It is also what the OpenSSF Scorecard check "Signed-Releases" looks for: a file whose name ends
  `.intoto.jsonl` on each of the five newest releases that have files (it reads the name only; the design and the
  scoring are in the decision record proposed in
  [saulpatinojr/HCW-HybridCloudWorks#1799](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1799)).
- **What.** `320-release-engine.yml` has a new `attest` job (keyless, `actions/attest-build-provenance` v4.2.2;
  `contents: read`, `id-token: write`, `attestations: write`; no checkout), and `release-upload` attaches
  `network_assessment_azure_engine-<version>.intoto.jsonl` after checking it against the files
  (`scripts/ci/check_provenance_subjects.sh`, then `gh attestation verify` for each file). Every job downloads the
  one `engine-dist` artifact the build job uploaded, so all of them handle the same bytes. Recorded under `Changed`
  in [`CHANGELOG.md`](CHANGELOG.md); the consumer's command is in `README.md`, "Verifying the engine wheel".
- **Consumers.** Each new engine release has a third file. The wheel and the sdist keep their names and addresses, so
  a pin by URL and sha256 is unaffected. The lab build may verify the wheel in its `core-update.yml` before it opens
  the bump pull request; that is its own change, noted in its `UPSTREAM.md` (until 2026-12-21 `docs/whats-new-upstream.md`).
- **Checked here (2026-11-24):** the subject check and both `gh attestation verify` forms were run against a real
  bundle and wheel of the sibling `HCW-CloudAssessor_App` (release `v0.3.2`, its stored attestation saved as JSON
  lines): exit code 0 for the real files, 1 for a changed file. Not run: the new job itself.
- **Open, at the next engine release (the owner pushes the tag, as always):**
  1. The run of `320 · Release Engine Package` for the tag is green, including `Attest the wheel and the sdist (keyless)`.
  2. The release lists three files, one ending `.intoto.jsonl`. PowerShell:

     ```powershell
     gh api "repos/saulpatinojr/HCW-NetworkEyes_App/releases?per_page=1" | ConvertFrom-Json | ForEach-Object { $_.tag_name; $_.assets.name }
     ```

     Success looks like: the new tag, then the wheel, the `.tar.gz` and the `.intoto.jsonl` file.
  3. The README's commands pass on the downloaded files (exit code 0).
  If the `attest` job or the check step fails, no release is created and nothing reaches the release page; the tag
  stays. If the last step fails, its message says whether a draft can be deleted or the release may already be public. A
  release that is not marked "Draft" is published: leave it, because its tag could never be used for a release again.
  For a passing fault (GitHub or Sigstore unreachable), re-run the failed jobs from the run's page. A run
  always uses the workflow file of the tagged commit, so a mistake in the workflow itself is not fixed by a re-run:
  fix it in a pull request and release the next version number instead (the old tag is left without a release).
- **Not possible:** provenance for `engine-v0.1.0` to `engine-v0.1.5`. They were never attested, so the Scorecard
  score rises one release at a time (2, 4, 6, 8, then 10 after the fifth release with the file).
- **Release immutability is on (read 2026-12-31).** This GitHub setting locks a release's files and tag once published
  ([GitHub Docs](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/establish-provenance-and-integrity/prevent-release-changes)).
  The workflow works with it: the files are attached to a draft before it is published. Since 2026-12-31
  `scripts/ci/publish_engine_release.py` does that in checked steps. Before, one `gh release create <tag> <files>` did, and
  that command deletes the release when the answer to its publish request is lost, which would lose the tag for good. Not
  proven yet: the script on a real tag.

### T-747 — The Scout scanner is fetched ahead of the scan (issue #427)
- **Status:** Partly done 2026-12-20 — step 1 below is done: in run 50422953801 of `200` (the push of `d89c288f` to
  `main`, 2026-12-19) each Docker Scout step of `build-images` (CLI and API) and `build-web` (web and migrator) prints
  `Using bundled binary`, after the seed step installed the pinned v1.30.0 scanner, and no "not fetched ahead" warning
  appears. Still open: steps 2 and 3 (a pins row for each new action commit, and removing all of it once upstream
  passes a token to its own download). Earlier status: workflow change done 2026-11-24.
- **Why.** `docker/scout-action` downloads its scanner (a 187 MB file) each time it starts, without signing in to
  GitHub, on an allowance of 60 requests an hour that the runner's network address shares with other people's jobs.
  When the allowance is spent the download answers `403`, the job fails before anything is scanned and the commit's
  images are not published
  ([#427](https://github.com/saulpatinojr/HCW-NetworkEyes_App/issues/427), upstream
  [docker/scout-action#116](https://github.com/docker/scout-action/issues/116)).
- **What.** `scripts/ci/seed_scout_scanner.sh` runs before the first Scout step of `build-images`, `build-web` and
  `rehearse-docker-login`. It fetches the file with the job's token, checks its sha256 against
  `scripts/ci/scout_scanner_pins.txt` and puts it where the action looks first. The Scout steps are unchanged, so a
  scan that cannot run still fails the job. `tests/security/test_scout_scanner_seed.py` holds it.
- **Still to do.**
  1. After the merge, open the run of `200 · Build Container Images` for the merge commit and check that each
     `Docker Scout` step prints `Using bundled binary`. A yellow warning titled "Docker Scout scanner not fetched
     ahead" means the fetch did not work and the old behaviour is still in force: record what it says here.
  2. When Dependabot moves `docker/scout-action` to a commit that has no row in the pins file, add
     `<commit> <release> <sha256>` in that pull request. The sha256 is shown beside
     `docker-scout-action_linux_amd64` under "Assets" on the release's page; the release is the one the action's
     `index.js` names at that commit (`const version = "v..."`). The row for v1.30.0 is already there.
  3. When upstream passes a token to its own download (issue 116 closed and released), remove the step, the script,
     the pins file and the test in one pull request.

### T-748 — The `network_assessment` wheel does not carry its data files
- **Status:** Done 2026-12-20. Found that day while fencing the CLI image's build context (`REVIEW.md` R-017) and fixed
  in the same pull request: `pyproject.toml` declares the data under `[tool.setuptools.package-data]`, and the new
  `tests/packaging/test_package_data.py` builds the wheel and fails if any tracked non-Python file under
  `network_assessment/` is missing from it (33 files on 2026-12-20). Whether the CLI image still needs
  `/app/network_assessment` (only `ModuleRunner`'s relative default path reads it) is left as it is; it stays.
  Not checked: a report or diagram run inside a built image. The description below is the finding as it was.
- **What is wrong.** `pyproject.toml` lists the package (`[tool.setuptools.packages.find]`) but no package data, and
  there is no `MANIFEST.in`, so a built wheel holds only the `.py` files. Checked on 2026-12-20 with
  `uv build --wheel --package network-assessment`: the wheel has 122 entries and none of the 32 tracked data files under
  `network_assessment/` (the shape catalogue `diagram_engine/data/*.json`, the report templates and assets under
  `report_engine/templates/`, the module manifests `modules/*/module.yaml` and the prompts `modules/*/prompts/*.txt`).
  Installed from that wheel into a clean virtual environment, `import network_assessment.diagram_engine.shape_catalog`
  logs "shape catalog missing" for both JSON files. The images install the package the same way (`uv pip install .`
  in the builder stage), so the copy under `/usr/local` lacks them too. Code that finds them through `__file__`
  (the report renderers and the shape catalogue) then looks in the installed copy. The CLI image keeps a copy of the
  source in `/app/network_assessment`, which `ModuleRunner` reads through a relative path, but the `network-assessment`
  command does not import from `/app`. The API image is likely unaffected if it starts through `python -m`, which puts
  `/app` first on the import path; that was not checked.
- **Not checked:** a report or diagram run inside a built image (no Docker engine where this was found).
- **Recommended action:** declare the data in `pyproject.toml` (`[tool.setuptools.package-data]`, as the engine package
  already does in `packages/network-assessment-azure-engine/pyproject.toml`), add a packaging test that builds the wheel
  and asserts the files are in it (like `tests/packaging/test_engine_wheel.py`), and then decide whether the CLI image
  still needs `/app/network_assessment` (only `ModuleRunner`'s relative default path reads it).

### T-749 — Remove the pip-audit exception for Pillow once a fixed release exists
- **Status:** Open since 2026-12-23. Review by 2027-01-31.
- **What it is.** [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) (medium) is a crash in Pillow's
  `ImageMath` module. Every release up to 13.0.0, the newest, has it, so the required `pip-audit` job failed on every
  pull request with nothing to upgrade to. Pillow arrives here through other packages and nothing in this repository
  uses `ImageMath`; `tests/unit/test_ci_hygiene.py` fails if that changes or if a second finding is ignored.
- **Recommended action:** when Dependabot proposes a fixed Pillow, delete `--ignore-vuln` and its comment from the
  `pip-audit` job in `300-test-codebase.yml`, that test, and this item.

### T-750 — The Azure deployment is proven on a real subscription (owner decision 2026-12-26)
On 2026-12-26 the owner asked for the build-out to live in this repository, with their own details kept out of it. That
replaces the "no Terraform here" half of T-504 for Azure only. `infrastructure/terraform/appliance-azure` is the result. Checked so
far: format, validity and tests with stand-in providers, and on 2026-12-27 a real build with the `0.9.1` images (migrations, local
administrator, a scan with the managed identity, a saved diagram, AI analysis, a report, the AI chat) and a real clean-up, checked
against Azure and Entra directly. It found the faults that `0.9.2` fixes. Later on
2026-12-27 `0.9.2` was built in the same subscription: all 39 items were created, no reserved name blocked the second
build, and the owner signed in with Microsoft Entra and confirmed it, with no client secret set. `cleanup.ps1` then
removed it, and a separate check of Azure and Entra found only the managed identity record that Entra keeps for 30 days. Open:
- The web, API and database-job containers share one managed identity, so each can read every secret in the vault. Split it
  per container before this is used for more than a demo.
- Add `Terraform (fmt, validate, test)` to the `Protect main` ruleset (owner).
