# Review — human-resolvable blockers

This file tracks **only** items that an engineer cannot resolve independently. Every entry
requires external input: an approval, a credential, an account, an access grant, or a decision
that belongs to a named owner outside the engineering task itself.

Anything an engineer can solve without external input belongs in [`TODO.md`](TODO.md), not here.

**Last reviewed:** 2026-12-20 (the owner's decisions of that day on R-012, R-017, R-018, R-026 step 3, R-028, R-031 and R-032)

| ID | Blocker | Owner | Status |
|---|---|---|---|
| [R-001](#r-001--aws-account-and-administrative-access) | AWS account + administrative access for first deploy | AWS account owner | Not tracked here — the deploy layer left this repository on 2026-09-15 (`TODO.md` T-504) |
| [R-002](#r-002--terraform-s3-state-backend-must-be-created-out-of-band) | Terraform S3 state backend + DynamoDB lock table | AWS account owner | Not tracked here — the deploy layer left this repository on 2026-09-15 (`TODO.md` T-504) |
| [R-003](#r-003--github-oidc-deploy-role-must-be-wired-into-ci) | GitHub OIDC deploy role wired into CI secrets | Repository admin | Not tracked here — the deploy layer left this repository on 2026-09-15 (`TODO.md` T-504) |
| [R-004](#r-004--acm-certificates-and-custom-domain-decision) | ACM certificates + custom-domain decision | DNS / domain owner | Not tracked here — the deploy layer left this repository on 2026-09-15 (`TODO.md` T-504) |
| [R-005](#r-005--amazon-bedrock-model-access-opt-in) | Amazon Bedrock foundation-model access opt-in | AWS account owner | Not tracked here — the deploy layer left this repository on 2026-09-15 (`TODO.md` T-504) |
| [R-006](#r-006--runtime-secrets-have-no-defaults-and-must-be-supplied) | Runtime secrets supplied at apply time | Security / secret owner | Not tracked here — left this repository on 2026-09-15 (`TODO.md` T-507) |
| [R-007](#r-007--azure-subscription-resource-provider-registration) | `Microsoft.AlertsManagement` provider registration | Azure subscription owner | Resolved — no longer required |
| [R-008](#r-008--live-azure-beta-acceptance-sign-off) | 0.8 beta exit — live Azure acceptance sign-off | Product owner | Not tracked here — deploy done 2026-08-28, acceptance outstanding; left this repository on 2026-09-15 (`TODO.md` T-507) |
| [R-009](#r-009--github-wiki-write-access-for-documentation-migration) | GitHub Wiki write access to publish prepared pages | Repository owner | Superseded 2026-10-27 — the wiki is deleted and long-form documentation goes in `docs/` (R-031); nothing is left to publish |
| [R-010](#r-010--the-dev-environment-has-no-protection-against-out-of-band-deletion) | Dev environment deleted out of band; no protection against a repeat | Azure subscription owner | Not tracked here — left this repository on 2026-09-15 (`TODO.md` T-507) |
| [R-011](#r-011--security-review-of-the-bring-your-own-ai-key-path-and-provider-egress) | Security review: bring-your-own AI key handling + firewall egress (outbound traffic) to Anthropic/OpenAI | Security | Half done 2026-12-18 — the application half is reviewed and its findings fixed; the firewall (egress) half is open and cannot be reviewed from this repository |
| [R-012](#r-012--token-for-a-shared-project-board) | Token type for a shared project board (PAT vs GitHub App / organization) | Repository owner | Withdrawn 2026-12-20 (owner decision) — no project-board token and no move to an organisation; `TODO.md` T-505 is withdrawn with it |
| [R-013](#r-013--bring-this-repository-live-the-docker-hub-repository-its-oidc-connection-and-the-first-publish) | Bring this repository live: the Docker Hub repository, its OIDC connection, the variables and the first publish | Repository owner | Decided 2026-12-18 — done: every step is complete, images are published and release `v0.9.0` is out (T-728) |
| [R-014](#r-014--move-the-wiki-and-delete-the-original-repository) | Move the Wiki, then delete the original repository | Repository owner | Superseded 2026-10-11 — this repository (the renamed original) is the product and is not deleted; the Wiki was to move here (R-023, itself superseded 2026-10-27 by R-031) |
| [R-015](#r-015--decide-the-customer-facing-appliance-repository-names) | Decide the customer-facing appliance repository names | Repository owner | Withdrawn 2026-10-25 — not this repository's decision |
| [R-016](#r-016--retire-appsnetwork-assessment-worker-and-its-image-and-service) | Retire `apps/network-assessment-worker` — placeholder that runs as an always-on service in a deployment | Repository owner | Decided 2026-10-27 — retire; implemented in this repository (dropping the service from a deployment is the deployer's step, `TODO.md` T-738) |
| [R-017](#r-017--stop-publishing-the-cli-image-on-every-push) | Stop building/publishing the CLI image `sha-<7>` (nothing in this repository pulls it except the release) | Repository owner | Decided 2026-12-20 (owner decision) — keep publishing it, with a fenced build context; implemented (the last stage copies `network_assessment/` only) |
| [R-018](#r-018--remove-network_assessmentreview-from-the-shipped-package) | Move `network_assessment/review/**` out of the shipped package and API image | Repository owner | Decided 2026-12-20 (owner decision) — moved to `scripts/readiness_review/`; implemented |
| [R-019](#r-019--diagram-editor-sends-network-topology-to-embeddiagramsnet) | Diagram editor posts network topology XML to public `embed.diagrams.net`; no offline path | Product owner / Security | Decided 2026-10-25 — self-host; implemented (ticket #248). Source decided 2026-12-21: jgraph's tagged source (option B) |
| [R-020](#r-020--aeonik-font-licence-and-oci-licence-label) | Aeonik typeface licence coverage; OCI label `Proprietary` vs Apache-2.0 `LICENSE` | Legal / brand | Resolved 2026-10-25 — licence label decided (Apache-2.0, done); font: no longer used (2026-12-27), replaced by Figtree under the SIL Open Font License |
| [R-021](#r-021--byo-api-mode-scope-for-10) | Ship 1.0 `saas`-only or complete R-011 first | Product owner / Security | Open — the application review is done and fixed (2026-12-18); the egress review (R-011) is what remains before `byo-api` ships in 1.0 |
| [R-022](#r-022--version-100-release-identity) | Version 1.0.0 identity: withdrawn `[1.0.0]` heading, version strings, first tag | Repository owner | Decided 2026-12-18 — the release to tag now is `v0.9.0`; `1.0.0` waits for the Critical and High findings. Version strings and heading done; `v0.9.0` was released on 2026-12-18 (`TODO.md` T-728) |
| [R-025](#r-025--the-drawio-mcp-route-is-internal-only) | Is `/api/drawio-mcp` public or internal only? | Repository owner | Decided 2026-10-24 — internal only; implemented (ticket #245) |
| [R-026](#r-026--owner-steps-after-the-governance-and-ci-hygiene-change) | Add three new checks to the `Protect main` ruleset; confirm private vulnerability reporting; the `370` token | Repository owner | Step 1 done; step 3 decided 2026-12-20 (owner decision: keep the `370` token); step 2 open (tickets #247, #252, #253) |
| [R-027](#r-027--remove-the-orphaned-cloud-trust-entries-of-the-earlier-repository-name) | Remove the cloud trust entries (Azure federated credentials, AWS role trust) that name this repository by its earlier name | Repository owner / cloud account owners | Open — not blocking |
| [R-028](#r-028--should-the-default-model-ids-of-the-bring-your-own-engines-follow-the-vendors-current-models) | Should the default model ids of the bring-your-own engines follow the vendors' current models? | Product owner | Decided 2026-12-20 (owner decision) — keep the defaults until a vendor announces a retirement date |
| [R-029](#r-029--the-appliance-and-core-repositories-are-out-of-board-scope) | The two appliance repositories and the earlier core repository (the other owner's, named on ticket #249): their state, and whether they belong on the HCW Field Applications board | Repository owner | Decided 2026-10-25 — out of board scope; nothing is written there |
| [R-030](#r-030--name-the-copyright-holder) | Name the copyright holder of the code in this repository | Repository owner | Decided 2026-10-26 — Hybrid Cloud Works (owner's statement); the name NetworkEyes was added to `NOTICE` on 2026-10-27 (owner's answer `names yes`), and the owner confirmed the logo exclusion (answer `logo ok`); nothing is open (see R-030) |
| [R-031](#r-031--where-long-form-documentation-lives-now) | Decide where long-form documentation lives now that the GitHub Wiki is deleted | Repository owner | Decision changed 2026-12-20 (owner decision) — long-form documentation is written on the HCW documentation site (docs.hybridcloudworks.com), not in this repository; implemented. (The `docs/` folder chosen on 2026-10-27 holds no documents any more.) |
| [R-032](#r-032--which-of-the-old-wiki-pages-come-back-into-docs) | Choose which of the deleted wiki's pages are restored into `docs/` | Repository owner | Superseded 2026-12-20 (owner decision) — nothing is restored; a page is written on the HCW documentation site when it is needed (R-031) |

---

## R-001 — AWS account and administrative access

> **Moved 2026-09-15.** The Terraform and workflows this blocker gates left this repository with `TODO.md` → T-504. It is not tracked here; this entry is kept as history.

**Problem**
The AWS Terraform under `infra/terraform/providers/aws/` and
`infra/terraform/environments/aws/` declares real resources across all eight module boundaries
(90 resources total), but none of it has ever been applied. There is no AWS account, no
administrative principal, and no bootstrap identity available to the engineering team.

**Why it blocks progress**
No AWS deployment step can begin. `terraform init` cannot reach a backend, `terraform plan`
cannot authenticate, and workflow `212-deploy-aws-split.yml` cannot be made functional. This is
the root dependency for R-002 through R-006.

**Required owner**
AWS account owner / cloud finance approver (account creation carries a billing commitment).

**Required action**
1. Provision or nominate the AWS account(s) for `dev` and `prod`.
2. Confirm the deployment region (the Terraform takes it as `var.aws_region`; a fixed
   `us-east-1` aliased provider is used for the CloudFront-scoped WAF regardless).
3. Grant an engineer a principal able to create IAM roles, an OIDC provider, S3, DynamoDB,
   VPC, ECS, RDS, CloudFront, WAFv2, KMS, Secrets Manager, and CloudWatch resources.

**Impact if unresolved**
AWS parity work stays code-only indefinitely. The repository continues to advertise an AWS
deployment path that cannot be executed, and the AWS half of the platform cannot be validated
before real use.

**References**
- `infra/terraform/providers/aws/` (ai, compute, database, identity, observability, runtime,
  security, storage)
- `infra/terraform/environments/aws/{dev,prod}/{platform,workload}/`
- `.github/workflows/212-deploy-aws-split.yml`
- Tracking issue #110 in the original repository (deleted — R-014)

**Recommended next step**
Name the account owner and confirm the target region and environment count (dev-only first, or
dev + prod together) before any further AWS engineering effort is scheduled.

---

## R-002 — Terraform S3 state backend must be created out of band

> **Moved 2026-09-15.** The Terraform and workflows this blocker gates left this repository with `TODO.md` → T-504. It is not tracked here; this entry is kept as history.

**Problem**
Every AWS root uses an empty `backend "s3" {}` block — the same init-time-configuration pattern
the Azure side uses for `backend "azurerm" {}`. The bucket and lock table must exist before the
first `terraform init`, and Terraform cannot create the backend it is about to use.

**Why it blocks progress**
`terraform init` fails without `-backend-config` values pointing at a real bucket and table. The
platform state and the workload state are separate, so both keys must be agreed before the first
plan.

**Required owner**
AWS account owner (depends on R-001).

**Required action**
Create, out of band or via a one-time bootstrap job mirroring Azure's
`000-bootstrap-backend.yml`:

| Input | What it is | How it is supplied |
|---|---|---|
| State bucket | S3 bucket for Terraform state, versioning + SSE enabled | `terraform init -backend-config="bucket=..."` |
| Lock table | DynamoDB table with a `LockID` (S) partition key | `-backend-config="dynamodb_table=..."` |
| State key | State object path | `-backend-config="key=aws/<env>/<platform\|workload>.tfstate"` |
| Region | Backend region | `-backend-config="region=..."` |

**Impact if unresolved**
No AWS Terraform command past `validate` can run. State would otherwise be local and
unshareable, which is unsafe for a CI-driven deploy.

**References**
- `infra/terraform/environments/aws/{dev,prod}/{platform,workload}/providers.tf`
- `.github/workflows/000-bootstrap-backend.yml` (the Azure equivalent to mirror)

**Recommended next step**
Decide bucket and table naming (the Azure convention is
`rg-cna-<env>-<region_short>-tfstate`; mirror it for AWS), then create them and record the four
`-backend-config` values in the repository's Actions variables.

---

## R-003 — GitHub OIDC deploy role must be wired into CI

> **Moved 2026-09-15.** The Terraform and workflows this blocker gates left this repository with `TODO.md` → T-504. It is not tracked here; this entry is kept as history.

**Problem**
The `identity` module provisions the GitHub OIDC provider and a deploy role assumable via
`AssumeRoleWithWebIdentity`, and exports it as the `github_deploy_role_arn` output. Nothing
consumes that output. CI trigger configuration was deliberately left out of scope of the AWS
code-generation work.

**Why it blocks progress**
Workflow `212-deploy-aws-split.yml` has no credential to assume, so it cannot authenticate to AWS
even once the guards are removed. The role ARN is account-specific and cannot be committed.

**Required owner**
Repository admin (GitHub secrets/variables) together with the AWS account owner (role creation).

**Required action**
1. Supply `github_owner` and `github_repository` as real values — they currently default to
   `<GITHUB_OWNER_PLACEHOLDER>` / `<GITHUB_REPO_PLACEHOLDER>` in
   `infra/terraform/providers/aws/identity/variables.tf` and
   `infra/terraform/environments/aws/{dev,prod}/workload/variables.tf`.
2. Apply the `identity` module, or import an existing OIDC provider if the account already has
   one (AWS permits only one GitHub OIDC provider per account).
3. Store the resulting `github_deploy_role_arn` as a repository secret and reference it from
   workflow 212.

**Impact if unresolved**
AWS CI/CD stays non-functional. Any interim workaround would mean long-lived AWS access keys in
GitHub, which contradicts the repository's OIDC-only credential policy.

**References**
- `infra/terraform/providers/aws/identity/` (`aws_iam_openid_connect_provider.github`)
- `.github/workflows/212-deploy-aws-split.yml`
- Related engineering task: [`TODO.md`](TODO.md) → T-201, T-202

**Recommended next step**
Confirm whether the target account already has a GitHub OIDC provider. If it does, the module
must import it rather than create it — plan for that before the first apply.

---

## R-004 — ACM certificates and custom-domain decision

> **Moved 2026-09-15.** The Terraform and workflows this blocker gates left this repository with `TODO.md` → T-504. It is not tracked here; this entry is kept as history.

**Problem**
TLS certificates are taken as **inputs** (`alb_certificate_arn`, `acm_certificate_arn`, both
defaulting to `null`). The Terraform deliberately does not mint an `aws_acm_certificate`, because
an unvalidated certificate resource hangs waiting on DNS validation.

**Why it blocks progress**
Without certificate ARNs the ALB HTTPS listener and the CloudFront viewer certificate cannot be
configured. The CloudFront certificate additionally **must** live in `us-east-1` regardless of
the deployment region.

**Required owner**
DNS / domain owner (certificate request and DNS validation records), with product input on
whether a custom domain is in scope for beta.

**Required action**
1. Decide whether the beta uses a custom domain (`custom_domain_name`, default `""`) or the
   generated CloudFront domain.
2. If a custom domain is used: request the two ACM certificates (regional for the ALB,
   `us-east-1` for CloudFront), publish the DNS validation records, and pass both ARNs in.
3. If Route 53 hosts the zone, an `aws_acm_certificate_validation` flow can be added instead —
   that is an engineering task once the zone owner is confirmed (see `TODO.md` → T-502).

**Impact if unresolved**
The AWS stack can only be deployed without HTTPS termination at the edge, which is not
acceptable for a delivery portal that people open from the internet.

**References**
- `infra/terraform/providers/aws/compute/` (ALB listener), `infra/terraform/providers/aws/security/`
  (CloudFront + WAFv2)

**Recommended next step**
Confirm the domain decision first — it determines whether R-004 is a two-certificate task or a
single CloudFront-default deployment with no certificate work at all.

---

## R-005 — Amazon Bedrock model access opt-in

> **Moved 2026-09-15.** The Terraform and workflows this blocker gates left this repository with `TODO.md` → T-504. It is not tracked here; this entry is kept as history.

**Problem**
Amazon Bedrock foundation-model access is granted per account **and** per region through a
console opt-in. No Terraform resource covers this step.

**Why it blocks progress**
`bedrock:InvokeModel` fails until the opt-in is complete, so the `ai` module's inference profile
resolves to a model the platform cannot call. The AI analysis path is a core platform capability,
not an optional extra.

**Required owner**
AWS account owner (the opt-in requires console access and acceptance of model EULA terms).

**Required action**
1. Enable foundation-model access in the Bedrock console for the deployment account and region.
2. Confirm the model IDs in the `ai` module's `model_ids` variable are available in that region;
   adjust the variable if not (that adjustment is an engineering task — `TODO.md` → T-303).

**Impact if unresolved**
AWS AI analysis is unavailable. The fallback is to keep calling the existing Azure OpenAI
endpoint from the AWS deployment, which reintroduces a cross-cloud dependency the AWS parity work
was meant to remove.

**References**
- `infra/terraform/providers/aws/ai/`
- Azure equivalent: AI Foundry `cognitive_deployment`, already Terraform-managed

**Recommended next step**
Perform the opt-in at the same time as R-001 account setup — it is a prerequisite with a
multi-hour approval delay for some models, so it should not be discovered late.

---

## R-006 — Runtime secrets have no defaults and must be supplied

> **Left this repository 2026-09-15** (`TODO.md` → T-507). It is not tracked here; this entry is history.

**Problem**
Five runtime inputs are declared `sensitive` with **no defaults** and are intentionally absent
from the repository.

**Why it blocks progress**
`terraform apply` on the workload root fails immediately without them. They cannot be committed,
generated by CI, or defaulted safely.

**Required owner**
Security / secret owner (whoever holds the Entra app registration and the Docker Hub
organization).

**Required action**
Supply at apply time, or seed into the chosen secret store:

| Variable | Purpose |
|---|---|
| `db_admin_password` | RDS PostgreSQL master password |
| `nextauth_secret` | NextAuth / Auth.js session secret |
| `entra_client_secret` | Entra ID app-registration client secret |
| `credential_encryption_key` | Application credential-encryption key |
| `dockerhub_username` / `dockerhub_token` | Private image pulls (optional — the module counts off when blank) |

**Impact if unresolved**
No workload apply is possible. Partial supply is worse than none: the database and runtime
modules would apply inconsistently and leave a half-provisioned environment.

**References**
- `infra/terraform/providers/aws/runtime/variables.tf`,
  `infra/terraform/providers/aws/database/variables.tf`
- `.env.example` (the equivalent Azure secret inventory)

**Recommended next step**
Decide where these live for AWS — Secrets Manager seeded out of band, or GitHub environment
secrets passed as `TF_VAR_*`. The Azure side uses Key Vault; the AWS `runtime` module already
provisions Secrets Manager entries, so seeding is the closer mirror.

---

## R-007 — Azure subscription resource-provider registration

> **Note 2026-09-15.** The `100-validate-prereqs` provider check and the `211` registration step this entry discusses are no longer in this repository (`TODO.md` → T-504).

**Status: Resolved — nothing is required of the subscription owner.**

**Original problem**
The Azure subscription was said to need `Microsoft.AlertsManagement` registered before workflow
`211-deploy-azure-split.yml` runs, because Application Insights smart-detection alert deployment
fails during apply if it is not, ~20 minutes into a run.

**Why it is no longer required**
The split refactor removed alerting from the Azure roots entirely. Verified against the current
Terraform on 2026-08-18 (`TODO.md` → T-104): `infra/` contains no `azurerm_application_insights`,
no `azurerm_monitor_smart_detector_alert_rule`, no `azurerm_monitor_metric_alert`, and no
`azurerm_monitor_action_group`. The only monitor resource left is
`azurerm_monitor_diagnostic_setting`, which belongs to `Microsoft.Insights`, not
`Microsoft.AlertsManagement`. Both `azapi_resource` declarations resolve to
`Microsoft.CognitiveServices` and `Microsoft.Network`. Workflow `100-validate-prereqs.yml` had
already reached the same conclusion in a code comment; this is the check against the Terraform
that confirms it.

**What replaced it**
Provider registration is now *asserted*, not assumed. Workflow `100-validate-prereqs.yml` checks
all ten namespaces the roots genuinely need — `Microsoft.App`, `.Network`, `.Storage`, `.KeyVault`,
`.DBforPostgreSQL`, `.CognitiveServices`, `.OperationalInsights`, `.Insights`, `.Cdn`, and
`.ManagedIdentity` — and fails in seconds with the exact `az provider register` command rather
than partway through apply. It previously checked only two of the ten, so the *class* of blocker
R-007 describes was real and largely unguarded; it is now closed for every provider at once, not
just this one.

**2026-08-28 addendum — the leftover register call in 211**
The first full `211` run under the RG-scoped deploy identities (rebuilt dev environment) failed
in seconds on a leftover from the pre-split era: both the `plan` and `apply` jobs still ran an
unconditional `az provider register --namespace Microsoft.App --wait`, which requires the
subscription-scope `register/action` this item says the deploy identity must never hold. That
step is now a read-only verification (fails with the one-time Owner command only on
`NotRegistered`), and all four environment roots set `resource_provider_registrations = "none"`
so the azurerm provider's default auto-registration cannot hit the same wall during plan.
Workflow 100 remains the gating assertion.

**If a future change reintroduces alerting**
Add `Microsoft.AlertsManagement` to `REQUIRED_PROVIDERS` in `100-validate-prereqs.yml` in the same
commit as the alert resource, and reopen this item — the registration is still a subscription-level
operation the deploy identity cannot perform itself.

**References**
- `.github/workflows/100-validate-prereqs.yml` (the `REQUIRED_PROVIDERS` list)
- `infra/terraform/providers/azure/observability/`
- `TODO.md` → T-104

---

## R-008 — Live Azure beta acceptance sign-off

> **Left this repository 2026-09-15** (`TODO.md` → T-507). It is not tracked here; this entry is history.

**Problem**
The repository is at `0.8.0b0`. Code, Terraform, workflows, and the changelog are aligned on
`main`, but the beta exit gate is live Azure execution: prerequisite validation, dev deploy,
Entra redirect update, runtime validation, and customer-like beta acceptance.

**Why it blocks progress**
Acceptance is a product judgement, not an engineering result. No amount of further engineering
work moves the release posture past `0.8 beta` without someone accepting the live evidence.

**Required owner**
Product owner (with the AWS/Azure account owners for the deploy windows).

**Required action**
1. ~~Schedule the live dev deploy window (workflows 100 → 200 → 211).~~ **Done 2026-08-28** —
   though not as a scheduled window: the dev environment had been deleted out of band (see R-010
   and `CNA-0.90-updates.md` §5), so it was rebuilt from nothing via `000` → `100` → `211`.
   Run `33169632082`, all jobs green.
2. **Review the deployment evidence artifacts produced by the workflow run.** These now exist:
   The run's deployment record (removed from this repository with T-504) recorded `health_status: healthy`, 100% origin
   health, and passing canary, staged-promotion, certificate and private-endpoint checks.
   **Read the two `required` markers before accepting** — `foundry_private_dns_validation` and
   `foundry_managed_identity_inference` are never set by any workflow step, so a `healthy`
   verdict does not cover the AI Foundry / Copilot path (`TODO.md` → T-415).
3. Accept or reject the customer-like beta acceptance run, and record the decision.
   Note the acceptance run has not happened yet: the rebuilt environment has an empty database,
   so there is no discovery, finding, or deliverable in it to accept against.

**Impact if unresolved**
The platform stays in beta indefinitely and cannot be offered to a client engagement, regardless
of code readiness.

**References**
- `.github/workflows/100-validate-prereqs.yml`, `200-build-images.yml`,
  `211-deploy-azure-split.yml`
- `scripts/ci/evaluate_deployment_evidence.py`
- [`CHANGELOG.md`](CHANGELOG.md) → `[0.8.0-beta]`

**Recommended next step**
Book the deploy window. R-007 no longer blocks it — see that item; provider registration is now
asserted by workflow `100-validate-prereqs.yml`, which should be run first regardless.

---

## R-009 — GitHub Wiki write access for documentation migration

> **Superseded 2026-10-27.** This item asked for write access to the GitHub Wiki so that seven prepared pages could be
> published there. The wiki was deleted on 2026-10-27 at the owner's order, and the owner decided (R-031, answer
> `docs-folder`) that long-form documentation lives in the `docs/` folder of this repository, changed in pull
> requests like code. There is no wiki to write to and nothing to publish, so no access is needed. The earlier steps
> were removed with `TODO.md` T-601 and T-602 (both withdrawn); T-103 is withdrawn too. The facts that the seven
> pages were meant to carry are still where this item said they were: in the repository, or in the handoff notes of
> `TODO.md` T-304 (the Log Analytics state-migration runbook) and T-401 (the `migrate/` reference). Which of the old
> wiki pages come back into `docs/` is a separate, later choice of the owner; it is recorded in R-032.

---

## R-010 — The dev environment has no protection against out-of-band deletion

> **Left this repository 2026-09-15** (`TODO.md` → T-507). It is not tracked here; this entry is history.

**Problem**
The entire Azure dev environment — workload resource group *and* the `-tfstate` resource group
holding the Terraform state — was deleted from the sandbox subscription around **2026-07-21**,
outside CI. No teardown workflow ran in that window (`330-teardown` last ran 2026-07-01), so the
deletion was performed directly against the subscription, consistent with a sandbox cost sweep.

It was rebuilt on 2026-08-28 (`CNA-0.90-updates.md` §5), but nothing prevents a repeat, and the
rebuild was not cheap: the state loss meant a from-scratch provision, six previously-unknown gaps
in the deploy identity's least-privilege role set, a soft-deleted Key Vault to recover and import,
and roughly half a day of a pre-demo schedule.

**Why it needs an owner**
Whether the sweep is intentional policy is not an engineering question. If the sandbox is *meant*
to be swept, the environment should not be treated as durable and the demo/engagement plan has to
budget a rebuild each time. If it is not meant to be swept, the environment needs protecting. Only
the subscription owner can say which.

**Required owner**
Azure subscription owner (of the sandbox subscription), with whoever administers the sandbox
sweep policy.

**Required action**
1. Establish whether a sweep policy exists for this subscription, what it targets, and on what
   schedule.
2. If the environment should persist: apply a `CanNotDelete` resource lock to
   `rg-cna-dev-scus` and `rg-cna-dev-scus-tfstate` at minimum — the state RG especially, since
   losing it is what turned a redeploy into a rebuild — or request an exclusion from the sweep.
3. If the environment is legitimately ephemeral: record that in the demo/engagement runbook so a
   rebuild is planned rather than discovered, and consider whether the tfstate backend should live
   in a subscription that is not swept.

**Impact if unresolved**
The next sweep repeats the same half-day recovery, at whatever moment it happens to land. The
permission gaps are now codified in `scripts/Initialize-CnaGitHubSecrets.ps1`, so a second rebuild
would be materially faster — but it would still be a rebuild, with a fresh, empty database.

**References**
- `CNA-0.90-updates.md` → §5 (the full rebuild record). That document was removed on 2026-10-27; its last version is in
  Git history, at commit a9312f15a98d9d54c0fff90f897eb5207e306e90 (for example `git show a9312f15a98d9d54c0fff90f897eb5207e306e90:CNA-0.90-updates.md`)
- [`TODO.md`](TODO.md) → T-416 (the drift check that detected this and told no one)
- The deployment record of that run (the rebuild's evidence; removed from this repository with T-504)

**Recommended next step**
Ask the sandbox administrator the one question that decides everything else: is
the sandbox subscription swept on a schedule, and can these two resource groups be excluded?

---

## R-011 — Security review of the bring-your-own AI key path and provider egress

**Problem**
The `byo-api` AI mode (`CHANGELOG.md` → Unreleased) introduces two things that did not exist
before and that need a human security review before they carry
user traffic:

1. **Admin-entered API keys stored in the application database.** An admin pastes an Anthropic
   and/or OpenAI key on `/admin/ai-engine`; it is probed against the provider, AES-256-GCM
   encrypted with the existing `CREDENTIAL_ENCRYPTION_KEY` scheme (`apps/network-assessment-web/lib/crypto.ts`),
   stored in `AppSetting` (`ai.byo.<provider>.apiKey`), and decrypted server-side only — by the
   web tier for its own completions and by network-assessment-api (`network_assessment/core/credential_crypto.py`) for chat.
   Only the last four characters are ever shown back. network-assessment-api therefore receives
   `CREDENTIAL_ENCRYPTION_KEY` in byo-api deployments, which it did not have before.
2. **New firewall egress** (egress is traffic that leaves the deployment for the internet). The platform root opens `api.anthropic.com` and `api.openai.com` on
   the Azure Firewall application rule when `ai_mode = byo-api` (nothing changes in `saas`). The
   AWS roots have no FQDN filter today; whether one should exist is part of the same review.

**Why it needs an owner**
Encryption-at-rest of third-party credentials, the decryption boundary, key-probe behaviour, and
outbound allow-list changes are policy decisions, not engineering ones. The implementation is
complete and tested (Node-generated interop vector, 51 Python + 22 web unit tests), but "complete"
is not "approved".

**Required owner**
Security.

**Required action**
1. Review the key lifecycle: entry (`admin/ai-engine/actions.ts`, admin-only), storage
   (`lib/ai-byo-credentials.ts`), decryption points (`lib/ai-engine.ts`,
   `apps/network-assessment-api/routers/chat.py`), and that no path logs, returns, or persists a plaintext key.
2. Approve or amend the two egress FQDNs and decide whether an AWS deployment needs an equivalent
   outbound control before its first byo-api deploy.
3. Confirm the key-probe (a `GET /v1/models` against the provider at save time) is acceptable, or
   ask for it to be disabled (`setByoApiKey(..., { probe: false })`).

**Impact if unresolved**
`byo-api` cannot be offered to users. `saas` deployments are unaffected — the code path is
inert when `NETWORK_ASSESSMENT_AI_MODE` is `saas` or unset.

**References**
- [`CLAUDE.md`](CLAUDE.md) → AI engine rules
- [`CHANGELOG.md`](CHANGELOG.md) → Unreleased → Added (first two entries)
- `.env.example` → GENAI ENGINE MODE + SWITCHING

**Update 2026-12-18: the application half is reviewed; the firewall half is still open**

This item asks for two reviews. They are recorded separately because only one of them can be done from this
repository.

- **The application half (required action 1 and 3) was reviewed on 2026-12-18.** It was a read-only review of the
  code at commit `e6b4ca2`: how a key is entered, checked against the provider, encrypted, stored, read back and
  removed, in the web tier and in the API. Outcome: **no Critical and no High finding**. It found Medium and Low
  findings, each with an id (M for Medium, L for Low).
- **Fixed in the change that records this update** (`CHANGELOG.md` → `[0.9.0]`, "Also in this release"), by the
  review's ids:
  - **M1** the actions that save and remove a key did not check the AI mode, so a key could be saved in `saas`.
    Saving is now refused unless the mode is `byo-api`. Removing stays allowed in every mode, so a leftover key can
    always be taken out.
  - **M3** the authorization and key-handling code had no tests. It has them now, in both tiers.
  - **M4** the web tier accepted a shortened integrity tag (the part of a stored value that proves it was not
    altered). Both tiers now refuse anything but a 12-byte nonce (the random value that is used once, for one
    encryption) and a full 16-byte tag. The stored format did not
    change.
  - **L1** the provider's address was not fixed in code. Every client is now built with the provider's official
    address, so the `ANTHROPIC_BASE_URL` and `OPENAI_BASE_URL` environment variables no longer move it.
  - **L2** the save-time key check and the web tier's calls had no time limit. They have one now: 10 seconds for
    the key check; 480 seconds and no repeat by the library for an analysis or report call (the library's own
    estimate for the longest answer the web tier asks for is 450 seconds, and a repeat would pay for it twice).
  - **L4** the API decrypted both providers' keys on every chat. It now decrypts only the one it will use.
  - **L5** chat had no rate limit. It now uses the same limiter the report and discovery actions use, with its own
    numbers. Known limits, said plainly: the limiter counts per web process, so with several web replicas each one
    counts separately; it covers chat only here (the analysis and compliance-check actions have no limit); and its
    numbers differ from the report limiter's (20 questions a minute for chat, 5 requests a minute for reports).
  - **L8** the web tier accepted an encryption key with junk after it and the API did not. Both are strict now.
  - **L10** a provider's error text reached the logs. Both tiers are covered now: a log line on an AI path holds a
    fixed label, the error's class and its HTTP status, never the provider's text (which can repeat the prompt, or a
    partly masked copy of the key). The call sites, so the next reader can check them:
    - API tier: the chat failure path (`routers/chat.py`, through `sanitize_downstream_error(..., log_raw_detail=False)`),
      the "topology classify failed" line in the same file (class only, and no engagement id), and the refusal line
      in `network_assessment/ai_engine/chat_agent.py` (the provider's refusal details are no longer logged).
    - Web tier, all through `lib/safe-error-log.ts`: `runAnalysis` and `runAllAnalysis` (`analysis/actions.ts`),
      `runComplianceCheck` and `runAllComplianceChecks` (`documents/actions.ts`), `generateDeliverable` and
      `runComprehensiveInBackground` (`deliverables/actions.ts`), `runInteractiveAssessmentInBackground`
      (`client-deliverables/actions.ts`), and the section and executive-summary failures in
      `lib/report-orchestrator.ts`.
    - Not changed, because they do not call an AI engine: the web tier's other `console.error` lines (discovery,
      cloud credentials, diagrams, blob storage, the encyclopedia report, sign-in). Some of them print a whole error
      object from an Azure or AWS library; that is a separate, wider question (`TODO.md` T-708 is the nearest row).
  - **L11** the pasted key was sent to the provider before the app knew it could store it; and `.env.example`
    named the encryption key setting ambiguously. Both corrected.
  - **M2** nothing told the administrator what data leaves for the provider. Answered by the owner's decision 1
    below: the page now says it, and a key is saved only after a tick.
  - **L6** every signed-in user could open the AI Engine page and see the last four characters of each key, and
    removing a key left no record. Answered by the owner's decision 2 below.
  - **L9** the mode can still be switched on through the old setting name (`CNA_AI_MODE`), which the images accept
    until a later release removes it. Nothing changed: the mode check added for M1 reads the mode through the same
    function as the rest of the app, so it honours the old name in the same way, and there is one mode setting, not
    two (owner decision 3).
- **Recorded as known limits, not fixed:**
  - **L3** there is no way to change `CREDENTIAL_ENCRYPTION_KEY` and keep the stored keys (owner decision 4 below;
    `TODO.md` T-707).
  - **L7** a stored value is not tied to the row it is stored in ("associated data"), so someone who can already
    write to the database could copy one provider's encrypted key into the other provider's row. Tying it would
    change the stored format in both languages, so it is left as a limit. It needs database write access, which
    already allows worse.
- **The owner's four decisions (2026-12-18), all implemented in the same change:**
  1. **Say what leaves, and require a tick.** In `byo-api` mode the AI Engine page lists what is sent to the
     provider, and a key is saved only after the administrator ticks "I understand". The server checks the tick, and
     who ticked it and when is kept with the key. An independent review of this change (2026-12-18) found the first
     list incomplete: it left out measured traffic and BGP state, monitoring set-up, Microsoft Defender for Cloud
     assessments, actual egress spend, report titles, the reason a subscription could not be scanned, and chat's
     engagement id and totals. The list was rewritten against every prompt builder and now ends with a catch-all
     ("anything the discovery collected about the network, anything in a finding, and the first part of any uploaded
     document can be sent"). It also says, separately, that report generation sends finding categories to
     `learn.microsoft.com` as search words. The wording has a version (`2026-12-19` now); a key ticked under the
     older wording keeps working, and the tick is asked again at the next save.
  2. **Administrators only, with a record.** Only administrators can open the AI Engine page. Every save,
     replacement and removal of a key is recorded with who and when, and shown on that page. The record is kept in
     the existing settings table, so no database change (migration) was needed. A general audit table for the whole
     app is still `TODO.md` T-708.
  3. **One setting is enough.** No second switch. `NETWORK_ASSESSMENT_AI_MODE=byo-api` is the opt-in, and an unset or
     unknown value means `saas` (documented in `.env.example` and `README.md`).
  4. **Document the encryption-key change for 1.0; do not build re-encryption.** Changing
     `CREDENTIAL_ENCRYPTION_KEY` makes every stored AI key and stored cloud secret unreadable until it is pasted in
     again, and the app fails closed. The plain sentence reaches the user on these paths (each has a test that
     fails if it stops arriving): AI analysis and compliance checks, single reports and the sectioned report (which
     now stops at once with the sentence, where it used to produce a report of "pending review" placeholders), and
     chat, where the API tier answers 503 with its own shorter sentence. For a stored AWS secret the sentence is on
     the failed discovery job; the button that started it still gives a general message. The exact sentences are
     in `.env.example` ("Encryption key").
- **The firewall half (required action 2) is not reviewed, and cannot be from here.** This repository has had no
  Terraform and no deployment code since 2026-09-15, so the rule that opens `api.anthropic.com` and
  `api.openai.com` lives with whoever deploys the images. That rule, and the question of an equivalent control on
  AWS, still need their own security review **where the deployment lives**. Nothing in this repository can stand in
  for it.
- **Status:** Open, for the firewall half only. The application half needs nothing more from the owner.

---

## R-012 — Token for a shared project board

> **Withdrawn 2026-12-20 (owner decision).** The owner chose neither option: no personal access token for a project
> board is created, and the repositories are not moved under an organisation. `TODO.md` T-505 (the `add-to-project`
> workflow) is withdrawn with it. Work stays visible per repository, which is what the "impact" line below already
> said would happen. The rest of this entry is kept as history.

**Problem**
`TODO.md` → T-505 wants one GitHub Project (v2) holding this repository's issues and pull requests, populated
automatically by an `add-to-project` workflow. User-owned Projects v2 are **not** reachable with a GitHub App
installation token, so the workflow needs either a fine-grained personal access token with `project` scope stored as
a secret in this repository, or the repositories moved under an organization where the App can hold the
`organization_projects` permission.

**Why it needs an owner**
Creating a long-lived personal token, or reorganizing the repositories under an organization, is
the repository owner's decision; a short-lived, identity-based option is preferred where
one exists.

**Required owner**
Repository owner.

**Required action**
Choose one:
1. Move the repositories under a GitHub organization, grant the App
   `organization_projects: write`, and use the App token in the `add-to-project` workflow; or
2. Create a classic personal access token with the `project` scope (GitHub's fine-grained tokens do not cover a
   user-owned project; check GitHub's current documentation before choosing), store it as `PROJECT_BOARD_TOKEN`
   here, and set a rotation reminder.

**Impact if unresolved**
Work stays visible per repository only. Nothing else depends on this.

**References**
- [`TODO.md`](TODO.md) → T-505

---

## R-013 — Bring this repository live: the Docker Hub repository, its OIDC connection and the first publish

> **Done 2026-12-18 (owner decision).** Every step below is done. Images have been published from this
> repository since 2026-10-25, the connection has both of its rulesets, and release `v0.9.0` went out through them on
> 2026-12-18 (<https://github.com/saulpatinojr/HCW-NetworkEyes_App/releases/tag/v0.9.0>). The text below is kept as the
> record of what was needed; `TODO.md` T-728 holds the steps as the recipe for the next release.

**Problem**
NetworkEyes stands alone (owner decision 2026-10-25): this repository builds, signs and publishes its own images to
Docker Hub and depends on nothing but itself and that registry. The publishing workflows read repository variables and
a Docker Hub OIDC connection that only the owner can create; none of them can be committed. Until they exist, no image
is published from this repository.

**Why it needs an owner**
Docker Hub repositories and OIDC connections, repository variables and branch protection are settings only the
repository owner can write.

**Required owner**
Repository owner.

**Required action** — `TODO.md` → T-728 has the pages, the subject-claim rules and the exact commands. In short, in
this order:
1. On Docker Hub, in the `hybridcloudworks` organisation, create the **public** repository `img-ne-appliance-app`.
2. In Docker Home, create the OIDC connection with one ruleset for `main` (used by `200`) and a second ruleset for
   `refs/tags/v*` (used by `310`), each with Image Push on that repository and **Read public repositories** ticked.
   Both exist since 2026-12-18, when the second one was added for release `v0.9.0`.
3. On this repository → *Settings → Secrets and variables → Actions → Variables*: `DOCKERHUB_NAMESPACE`,
   `DOCKERHUB_CONNECTION` (not `DOCKERHUB_ENABLED` yet: step 4). No registry token is created for publishing (the registry cleanup
   `370` still uses a personal access token, step 3 of R-026). Leave *Actions → General → Workflow permissions* on
   *read-only*, which is how it is set (read 2026-10-25): `310` declares its own `contents: write` for the release job.
4. Decide Docker Scout's credential and run the dry run of the connection (`200` with `rehearsal` ticked: one job that
   logs in, pushes, signs, attests, verifies and tags a throwaway image `rehearsal-<run id>`, which you remove by
   hand); both are in T-728. Only when the dry run is green and the Scout decision is settled, set
   `DOCKERHUB_ENABLED` to `true`.
5. Run `200 · Build Container Images` once from *Run workflow* (or push to `main` touching a Dockerfile). To release:
   The first real build (2026-10-25) left the CLI image tagged `3762d27` instead of `sha-3762d27` (fixed by giving the CLI row the prefix `sha-`); that stray tag can be deleted by hand on Docker Hub (repository → Tags). Nothing deletes it and `370` does not match it.
   run `310 · Release CLI Tool` as a dry run first, then tag the commit it names (README → *Publishing the images*; the checks are under *Verifying images*).
6. Keep the branch protection on `main` here (required check `300 · Test Codebase`, review requirements).

**Impact if unresolved**
No image is published from this repository, so there is nothing to scan, sign, release or pull.

**References**
- [`TODO.md`](TODO.md) → T-728 (the owner steps with commands)
- `.github/workflows/200-build-images.yml`, `310-release-version.yml`, `370-registry-cleanup.yml`
  (the variables each reads are in its header and `vars.*` references)

---

## R-014 — Move the Wiki and delete the original repository

> **Superseded 2026-10-11.** The original repository is this one, renamed `HCW-NetworkEyes_App`. On 2026-10-10 the
> owner merged the lineage of the separate core repository back here, and on 2026-10-11 decided that this repository is
> the product and the separate core repository is reference only. Nothing here is deleted. Of the earlier plan only
> the Wiki move survives, reversed in direction: the pages on the earlier core repository's wiki come back to this
> repository's wiki (R-023). The earlier plan (delete the original after repointing other repositories' variables and
> migrating the legacy container packages) is withdrawn; this repository sets nothing in any other repository.
> **The Wiki move that survived is superseded too (2026-10-27):** this repository's wiki was deleted, so the pages do
> not move there (R-023), and long-form documentation goes in the `docs/` folder instead (R-031).

---

## R-015 — Decide the customer-facing appliance repository names

> **Withdrawn 2026-10-25.** The repositories that deploy the images belong to another owner's account and are not
> part of this repository (NetworkEyes stands alone, see R-013). Their names are not this repository's decision, and
> the variables, dispatch targets and review-engine constants the earlier text said a rename would touch no longer exist.

---

## R-016 — Retire `apps/network-assessment-worker` and its image and service

**Problem**
`apps/network-assessment-worker/main.py` is a 102-line placeholder: it writes a "NetworkEyes publish placeholder" HTML
file for a hard-coded `sample-engagement` and exits. `POST /publish` superseded it
(`CHANGELOG.md`, "The client-portal publish story is real"). A deployment of the images still runs it as an
always-on service, so it exits and restarts continuously, and its image is built and scanned on every push.
Observed 2026-10-27 by building and running the image: it cannot reach even that placeholder, because its Dockerfile
copies only `apps/network-assessment-worker`, not the `network_assessment` package that `main.py` imports, so the container
stops at start with `ModuleNotFoundError` (on `main`, before the rename, the same error named the old package).

**Why it needs an owner**
Removing it changes the published image set (the `worker` image and its `worker-<version>` release tag), which consumers rely on and which `CLAUDE.md`
(*The image contract*) says is never a unilateral cleanup.

**Required owner**
Repository owner.

**Required action**
Approve deleting `apps/network-assessment-worker` and its Dockerfile and build job here, recorded under `Changed` in `CHANGELOG.md`
and in the release notes so that whoever deploys the images can drop the worker service.

**Decision (owner, 2026-10-27): `retire`.** Implemented on 2026-10-27 (see `CHANGELOG.md` under `Changed`, and `TODO.md` T-738).

**What now applies**
- `apps/network-assessment-worker` (its `Dockerfile` and `main.py`), its build job in `200-build-images.yml`, its digest and tag
  in `tag-images`, its version tag and digest in `310-release-version.yml` and `scripts/ci/release_digests.sh`, and its `worker`
  dependency group in `pyproject.toml` and `uv.lock` are removed. The published image set is four images (`cli`, `api`, `web`,
  `migrator`); the `worker` image and its `worker-<version>` release tag are no longer built or published.
- **Nothing in the registry was touched.** The existing `worker-sha-<7>`, `worker-latest` and `worker-<version>` tags stay on Docker
  Hub. `370-registry-cleanup.yml` keeps the `worker` pattern and `worker-latest` on purpose: the old sha tags still age out by the
  rule they always had (nothing new is deleted), whereas dropping the pattern would make each of them permanent and could stop the
  whole prune on one tag with no digest. The owner may delete the old `worker-` tags by hand and then remove the pattern.
- The next release's notes (the template is in `310-release-version.yml`) say that the worker image is gone and that its service
  can be dropped; `CHANGELOG.md` (Unreleased, `Changed`) and `TODO.md` T-738 say the same, and the one sentence for a deployer is:
  **if your deployment runs a service from the `worker` image, remove that service; nothing else changes.**
- Not done here, because it is not this repository's job: removing the worker service from a deployment (the Terraform and
  the container definitions live outside this repository). Until the deployer does it, the service keeps running whatever
  worker image it already has; no new one is built.
- The review engine records the retirement (`network_assessment/review/areas/python_engine_api.py`, finding
  `python-engine-api:worker-retirement`, id unchanged), and `tests/unit/test_network_assessment_api_worker_decision.py` keeps the
  invariant: `POST /publish` exists and nothing builds, tags or releases a worker.

**Impact if unresolved**
Resolved in this repository: no more wasted build and scan time for an image that cannot start, no `worker` row in the digest table
or the release notes, and no documentation that describes a component that does nothing. Still open outside it: a deployment that
runs the worker service keeps a permanently restarting container until its owner removes the service.

**References**
- v1.0 review findings IMG-003, ARCH-004, ARCH-101, PY-016
- `CHANGELOG.md` (Unreleased, `Changed`), `TODO.md` T-738

## R-017 — Stop publishing the CLI image on every push

**Problem**
Nothing in this repository pulls the CLI image (`sha-<7>`) except the release, which gives it the `<version>` tag (the other three images get `<component>-<version>`).
It is the largest image (draw.io + Electron + Xvfb) and its root
`COPY . .` ships `TODO.md`, `REVIEW.md` and `network_assessment/review/**` inside an artifact that users pull.

**Required owner**
Repository owner.

**Required action**
Decide: keep the CLI image as a developer-only local build (`docker-compose.yml` already has it) and
drop it from `200-build-images.yml` and `310` (a release would then lose the plain `<version>` tag, which sits on the CLI image); or
keep publishing and fence the build context.

**Impact if unresolved**
Extra build time and scan noise on every push; repository-internal documents in a shipped image.

**References**
- v1.0 review findings IMG-006, IMG-007, ARCH-102, PROD-004

**Decision (owner, 2026-12-20):** keep publishing the CLI image, and fence its build context. Tags and names do not
change (image contract item 1 in `CLAUDE.md`), so a release still gives the CLI image its plain `<version>` tag.

**What was done:** the last stage of the root `Dockerfile` copied the whole build context (`COPY . .`). It now copies
only `network_assessment/` into `/app`, the same folder the API image copies. The CLI itself runs from the package
installed under `/usr/local`; the folder stays in `/app` because `ModuleRunner` reads the module manifests from the
relative path `network_assessment/modules/*/module.yaml`. The installed package did not carry its data files; that
was fixed in the same pull request (`TODO.md` T-748). The licence texts are in the installed package's metadata. Checked against the tree on
2026-12-20: the old copy did not ship `TODO.md`, `REVIEW.md`, `CHANGELOG.md`, `REFACTOR_APP.md`, `tests/` or
`.github/` any more (`.dockerignore` already left out root Markdown other than `README.md`, `tests/` and `.github/`),
but it did ship `README.md`, `scripts/` (with the review tooling of R-018), `docs/`, `apps/` (the web and API source),
`packages/` (a second copy of the engine source), `docker-compose.yml`, `uv.lock` and the repository settings files.
None of those is in the image now. `tests/security/test_lab_boundary.py` fails if a whole-context copy comes back,
and `tests/security/test_image_build_trigger_covers_copies.py` no longer needs its one exception, so it now checks
every input of every image (which also removes limit 1 of `TODO.md` T-739). Not checked here: a Docker build, because no
Docker engine runs where this was written. On the pull request only the CI job `Docker Build Smoke Test` builds the
CLI stage, and it runs the command's `--help`, so it proves the image builds and starts, not that a report or diagram
run works inside it (`Image Scan (Trivy)` builds the web images and `Lab Boundary Image` builds the lab target).

**Status:** Decided 2026-12-20 (owner decision); implemented.

## R-018 — Remove `network_assessment/review/**` from the shipped package

**Problem**
`network_assessment/review/**` (3,451 lines) is the repository's production-readiness review engine. No product
code imports it (`grep 'network_assessment\.review' apps network_assessment scripts` → 0), yet it is installed into the API image
and its 26 test files consume 54 % of unit-test runtime.

**Required owner**
Repository owner.

**Required action**
Approve moving it under `scripts/` (or a separate tooling package) with its tests, so the shipped
`network_assessment` package contains product code only.

**Impact if unresolved**
Larger images and slower CI; no user impact.

**References**
- v1.0 review findings ARCH-104, PY-014

**Decision (owner, 2026-12-20):** move it out of the shipped package.

**What was done:** the review engine now lives in `scripts/readiness_review/` and is imported as `readiness_review`
(`pythonpath = ["scripts"]` in the pytest settings of `pyproject.toml`). Its 27 test files stay in `tests/unit/` with
the new import. Nothing in `apps/` or `network_assessment/` imported it (checked with `grep` on 2026-12-20), so no
product code changed. The `network_assessment` wheel no longer contains it (the package list is
`network_assessment*` under `[tool.setuptools.packages.find]`, and the folder is no longer under `network_assessment/`),
so neither the API image nor the CLI image installs it, and with R-017 neither copies `scripts/` either. It still runs
in CI with the other unit tests, so the CI time it costs is unchanged; making it a separate, optional job would be a
change of its own.

**Status:** Decided 2026-12-20 (owner decision); implemented.

## R-019 — Diagram editor sends network topology to `embed.diagrams.net`

**Problem**
`apps/network-assessment-web/components/diagrams/DrawioEmbed.tsx` iframes the public draw.io embed and posts the
engagement's `.drawio` XML into it. There is no self-hosted or offline fallback, so an appliance
without internet egress from the analyst's browser shows a blank editor, and every user's
network architecture leaves the appliance boundary to a third party.

**Required owner**
Product owner (feature) and Security (data governance).

**Required action**
Choose: self-host draw.io (static bundle served by the web tier, or a container), or document the
dependency as a user opt-in with a data-handling statement.

**Decision (2026-10-25, ticket #248, taken under the owner's instruction to close the open issues): `self-host`.**
The editor is the draw.io web app (jgraph/drawio, Apache-2.0), served by the web image under `/drawio/`. Until
2026-12-21 it came from the `draw.war` file of a release; since then it comes from the release's tagged source (see
"Decision (2026-12-21)" below), pinned by version, tag commit and sha256 in the `drawio-webapp` stage of
`apps/network-assessment-web/Dockerfile`. Not chosen: a user
opt-in to the public service (a data-handling statement does not make a user's network layout leave the
appliance) and disabling the Diagram page (the page is the product's editor).

**What now applies**
- The iframe loads `/drawio/index.html?embed=1&proto=json&offline=1&stealth=1&...` from the same deployment. No request
  goes to a draw.io or diagrams.net host, and the page needs no internet egress from the analyst's browser.
- The editor's files carry their own Content-Security-Policy (`next.config.ts`, values in `lib/drawio-embed.ts`):
  `default-src 'none'`, `connect-src 'self'`, no inline script. Even a hostile diagram cannot make the browser send data to
  another host. The application's own CSP now has `frame-src 'self'` only.
- The editor runs in a sandbox without `allow-same-origin`, so its scripts get an opaque origin and cannot read the
  application's cookies, storage or same-origin responses. The sandbox is set twice: as the `sandbox` attribute of the
  iframe and as the `sandbox` directive of the editor's own CSP, so it also holds when someone opens
  `/drawio/index.html` directly (without the directive that visit would run the editor as the application's origin, with
  the session cookie readable; checked in a browser, see `CHANGELOG.md`). The editor's service worker files are deleted
  from the image so nothing registers one on the application's origin. The price of the sandbox is that the host page
  answers the editor with `postMessage(..., "*")` (the only target an opaque origin accepts) to the one window it
  created, and that `/drawio/*` is sent with `Access-Control-Allow-Origin: *`: the editor fetches its language file with
  XHR and an opaque origin needs CORS for that. Those files are public Apache-2.0 static content with no user data;
  a browser that applies Private Network Access lets any website read them from an appliance on a private address,
  which exposes nothing that is not public. Scoping the header to the fetched paths was left out: the set of paths
  depends on which editor features are used, and a miss breaks the editor.
- The files in the image are read-only (mode 444/555) and carry the version and the commit in the image labels
  `io.github.saulpatinojr.drawio-webapp.version` and `io.github.saulpatinojr.drawio-webapp.commit`.
- The "Launch draw.io" link to the public site on the Diagram page is gone, and the MCP `create_diagram` result returns
  the same-origin path instead of the public viewer.
- Guards: `apps/network-assessment-web/lib/drawio-embed.test.ts` (embed URL has no host; every CSP directive has exactly its expected
  sources, no bare `*`, host or scheme; the CSP carries the sandbox without `allow-same-origin`; `next.config.ts` sends
  those headers on `/drawio/:path*`; the middleware matcher leaves the path out; no web source or test file names a public
  host), `apps/network-assessment-web/components/diagrams/DrawioEmbed.test.tsx` (the rendered iframe is sandboxed; messages from another
  window or another origin are ignored; replies go to the iframe's window only) and
  `tests/security/test_drawio_self_hosted.py` (the three pins and their shape, the fetch of the pinned commit, the
  commit and the checksum verified before the files move in one `&&` chain, the checksum script against its own Python
  version, the trim fails closed, read-only files, licence, labels, the weekly workflow, no live file names a public
  host).
- **Owner and cadence:** the repository owner owns the pin. Review it monthly (the first Monday of the month) and on
  every security advisory. Since 2026-12-21 the pin covers all three images that carry draw.io, at one version (see
  "Decision (2026-12-21, owner): one draw.io version on every image" below): the web image's editor (`ARG
  DRAWIO_WEBAPP_VERSION`, `ARG DRAWIO_COMMIT`, `ARG DRAWIO_SOURCE_SHA256`) and the draw.io desktop app that the CLI
  image (`Dockerfile`) and the API image (`apps/network-assessment-api/Dockerfile`) install for headless diagram export
  (`ARG DRAWIO_VERSION`, `ARG DRAWIO_SHA256` in each). The workflow `380 · draw.io Editor Pin Check` runs weekly. It
  fails the run if the three versions differ or the two desktop checksums differ; checks that `ARG DRAWIO_COMMIT` is the
  commit of the pinned version's tag; checks that the version is a published jgraph/drawio-desktop release with
  `drawio-amd64-<version>.deb` and that the downloaded file has the pinned sha256 (and warns if that desktop release's
  `drawio` submodule is not the web pin's commit). It works out the newest version all three images can share (the
  newest published drawio-desktop release with an amd64 `.deb` whose version also has a jgraph/drawio tag) and compares
  the pin with it and with jgraph's stable channel (the newest "Moves the stable channel to x.y.z" line of the newest
  release's ChangeLog; without one, a warning). The pin is behind when it is older than either. A pin ahead of the
  stable channel is reported, not counted, and a newer jgraph/drawio release that drawio-desktop has not built is
  named, not counted. It lists the advisories of jgraph/drawio and jgraph/drawio-desktop published since the pinned
  release, and opens or updates one issue titled "draw.io editor pin is out of date" (it closes it when the pin is
  current). When the pin is behind the newest shared version, the issue gives all the new `ARG` values: the version,
  the commit of its tag and the checksum of its editor files for the web image, which the run computes the way the
  image build does, and the sha256 of the `.deb` for the two desktop images, which the run downloads and hashes. An advisory a reviewed bump has answered goes in the workflow's `REVIEWED_ADVISORIES`, with its reason in this entry; the check then lists it as reviewed and does not count it (`tests/security/test_drawio_self_hosted.py` fails on an id this entry does not name). Advisories:
  https://github.com/jgraph/drawio/security/advisories and https://github.com/jgraph/drawio-desktop/security/advisories. At 33.0.9 (bumped on 2026-12-30 from 33.0.6, issue #504, see "Bump (2026-12-30)" below; 33.0.6 came on 2026-12-21 from 33.0.2 so that all three images carry one version, see the decision below; 33.0.2 came the same day from 32.8.8, issue #483: the last release with a `draw.war`; 32.8.8 came on 2026-12-16 from 32.8.3, issue #465; 32.8.3 came on 2026-12-16 from 32.8.2, issue #453; 32.8.2 came on 2026-12-10 from 32.8.0, issue #443; 32.8.0 came on 2026-12-05 from 32.7.4, issue #429; 32.7.4 came on 2026-11-23 from 32.6.10, issue #414; 32.6.10
  came on 2026-11-16 from 32.6.9, issue #378, and 32.6.9 on 2026-11-04 from 32.6.1, issue #340) the published ones are outside the pin or do not reach this image: the newest, GHSA-3q4r-6pqr-4hwh (moderate, read 2026-12-21: an unauthenticated request to `/embed2.js` can exhaust the server's memory through chunked responses; affected "<= 32.8.8", no patched version), is in the Java servlet `EmbedServlet2` (`src/main/server/java/com/mxgraph/online/EmbedServlet2.java`), which ships in the war's `WEB-INF`; the Dockerfile deletes `WEB-INF` before any file reaches the runner (and its trim fails if it is still there), the image runs no Java, and Next.js serves only static files, so there is no servlet to reach. jgraph deleted the Java back end in 33.0.4, which is why no fixed release exists; at 33.0.6 the tag's `src/main/webapp/WEB-INF` holds only three configuration files (`appengine-web.xml`, `logging.properties`, `web.xml`), no jar and no servlet, and the trim deletes them too. It is named in the weekly check's `REVIEWED_ADVISORIES` for that reason, not because a release fixes it. The one before it, GHSA-4q7r-4c32-hxqp (high, any website could take a signed-in user's storage access token through embed mode), names draw.io 32.8.2, the reason for the bump to 32.8.3 (it concerns draw.io's own hosts; this copy runs offline in a sandbox with no origin of its own and holds no token; 32.8.3 fixes it, and it is named in the weekly check's `REVIEWED_ADVISORIES`; at 32.8.8 it is older than the pinned release and drops out of the check's window anyway, so the entry only matters if the pin ever goes back); the one before it, GHSA-55cm-f4p8-xq88
  (moderate, a crafted diagram can freeze the editor tab through a regular expression in an SVG image's
  `editableCssRules` style), lists "<= 32.6.8" as affected and says it is fixed in 32.6.9;
  the two before it, GHSA-v2pv-rjf8-9w9v and GHSA-ff67-v9r9-6877, fixed in 31.4.6, are query-parameter exfiltration
  bugs of the kind that `connect-src 'self'` and the sandbox cap anyway). No advisory of jgraph/drawio-desktop is
  named here; the weekly check lists any published after the pinned desktop release. To bump: change the seven ARG
  lines together (the weekly check's issue gives them), check that the trim still fits the new `src/main/webapp` (no
  new server-side file or service worker), run the web and security tests, rebuild the three images (the CLI and API
  builds run `drawio --version`), repeat the browser check, add a `CHANGELOG.md` line.
- Known limits: the pin is **ahead** of jgraph's stable channel. On 2026-12-30 the stable channel is still 33.0.2
  (ChangeLog, 33.0.3: "Moves the stable channel to 33.0.2"; no later entry up to 33.0.9 moves it) and the pin is
  33.0.9; it went past the stable channel on 2026-12-21 with 33.0.6, jgraph's newest release that day, because drawio-desktop published no 33.0.2 and every image must carry one version (see the
  decision below). jgraph calls the stable channel the version it serves its own users, so 33.0.6 has had less use
  than 33.0.2, and so has 33.0.9; the weekly check reports the gap on every run rather than hiding it. drawio-desktop does not build
  every jgraph/drawio release, so the pin can only move to a version both publish; a security fix in a jgraph/drawio
  release that drawio-desktop has not built reaches the images only when drawio-desktop catches up, or by splitting
  the versions again, which would be an owner decision (the issue's advisories list is the cue to read). The Docker image `jgraph/drawio` was not chosen as the source: it is a whole
  server, and taking its static files would pin an image digest whose contents are harder to review than one folder
  of a tagged commit.
  The draw.io project calls its Docker image "a test version" and sells a supported production edition;
  the Apache-2.0 code is free to use as done here, but support and security fixes come from bumping the pin. Dependabot
  cannot track a tagged source folder (the reminder above stands in for it). The editor files add about 65 MB to the web
  image. Local development has no `/drawio/` until the files are copied in (comment on the Dockerfile stage).

**Decision (2026-12-21, owner, option B): take the editor from jgraph's tagged source.** jgraph stopped attaching
`draw.war` to releases after 33.0.2 (ChangeLog, 33.0.3: "Releases no longer carry draw.war"; 33.0.4 deleted the Java
back end), which left the image unable to take any later release. Every tag still holds the built static web app in
`src/main/webapp/` (the same files the war zipped, without the compiled Java), so the `drawio-webapp` stage now:
- fetches the one pinned commit (`ARG DRAWIO_COMMIT`, the commit the release's tag points to) from
  `https://github.com/jgraph/drawio.git`, shallow and without file contents, then checks out `src/main/webapp` only
  (about 35 MB downloaded); git verifies every object it receives against its hash, and the build fails if the fetched
  commit is not the pinned one;
- checks the files a second, independent way: `ARG DRAWIO_SOURCE_SHA256` is the sha256 of the folder's contents made by
  `apps/network-assessment-web/scripts/drawio-webapp-sha256.sh` (each file's sha256 and path, sorted, then hashed; a
  symbolic link makes it fail). It does not depend on how the files were downloaded, so it can be recomputed from any
  copy of the tag, and the weekly check computes it for a new version with the same script;
- applies the same trim as before. The folder of the 33.0.2 tag holds exactly the files of the 33.0.2 war apart from
  `WEB-INF/classes` (compiled Java, deleted with `WEB-INF` either way), so the trimmed result has the same file list;
  three bundles differ in content (`js/app.min.js`, `js/viewer.min.js`, `js/viewer-static.min.js`: the tag holds the
  builds jgraph committed, the war rebuilt them from the public sources), and the two viewer bundles are deleted by the
  trim. Compared on 2026-12-21: 33.0.6's folder has the same layout plus one editor source file
  (`js/diagramly/StorageBrowser.js`), so the trim also fits the newest release.
The pin was first set to 33.0.2, jgraph's stable channel. Checked on 2026-12-21: the trimmed folder of the 33.0.2
tag, served with the editor's own CSP and loaded in the app's sandboxed iframe in headless Chromium, answers `init`,
loads a diagram sent with `load`, exports it with the sample shape in it, and after the shape is deleted and Ctrl+S
pressed sends a `save` without it; no request left the local origin and no CSP violation was logged (the same check
passed on 33.0.6's folder). Not checked here: the image build itself (no Docker daemon in the session; CI builds it).

**Decision (2026-12-21, owner): one draw.io version on every image, 33.0.6.** The owner asked for the draw.io update
on the other two images too, with all three on the same version. Until then the CLI and API images installed the
draw.io desktop app 31.3.2 while the web image served the 33.0.2 editor, and the weekly check read only the web pin.
drawio-desktop has no 33.0.2 release (its `.deb` URL answers 404); its releases near it are 32.8.8 and 33.0.6. 33.0.6
is therefore the only version all three can share at or after the web pin, and the desktop release v33.0.6 embeds
exactly the jgraph/drawio commit of tag v33.0.6 (`d2c1132c3aa9419de52377d4e80412d9f55578e0`, its `drawio` submodule),
so the three images run the same editor code. What was checked on 2026-12-21:
- the web pin: tag v33.0.6 is an annotated tag that leads to commit `d2c1132c3aa9419de52377d4e80412d9f55578e0`
  (`git ls-remote`); its `src/main/webapp`, fetched the way the image build fetches it, gives `ARG
  DRAWIO_SOURCE_SHA256=0b3a7729de171ea269f0a7f4f31328f35734508027c9ef0f6414bb879a2e25ff` with
  `scripts/drawio-webapp-sha256.sh` (the same script reproduces the old 33.0.2 value from the 33.0.2 tag); the folder
  has the 33.0.2 layout minus the jars and client id files of `WEB-INF` plus `js/diagramly/StorageBrowser.js`, and the
  stage's trim, run on it, passes all its checks (about 68 MB left, the same as 33.0.2);
- the desktop pin: `drawio-amd64-33.0.6.deb` has sha256
  `16810174f9ec5d567b021b13e048e4bea95bc663d0253ff12d803ab8e2eaef82`, computed on the downloaded file and equal to
  jgraph's `Files-SHA256-Hashes.txt` of the release; its package dependencies are the same as 31.3.2's; extracted, it
  answers `--version` with `33.0.6` and exports a sample diagram to SVG and PNG headlessly under `xvfb-run` with
  `--no-sandbox`, as `scripts/drawio-headless.sh` runs it (on the session's Ubuntu 24.04, not in the Debian 13 image:
  the session could not reach the Debian package mirrors).
Not checked here: the three image builds (the session's Docker daemon could not reach the Debian mirrors or every
registry; CI builds them, and the CLI and API builds run `drawio --version`), and the browser check on the trimmed
33.0.6 folder was not repeated (it passed earlier the same day, see above). What changed between 33.0.2 and 33.0.6
(jgraph's ChangeLog): 33.0.3 moved the stable channel and stopped attaching `draw.war`; 33.0.4 deleted the Java back
end and brought a large interface change ("Fusion 2.0", dialogs moved to new templates, sentence-case labels), with
host checks for `embed2`, the proxy and egress; 33.0.5 fixed selection slow-downs; 33.0.6 tightened the host checks
again ("refuse a host with an escaped port or brackets") and added a banner that offers to add draw.io to an AI
assistant. None of the host checks reach this copy (no server, no proxy, `connect-src 'self'`); the interface change
and the banner are what the browser check should look at on the next bump.

**Impact if unresolved**
Resolved: no network topology leaves the deployment through the editor.

**References**
- v1.0 review findings UI-002, ARCH-012

**Bump (2026-12-30, issue #504): 33.0.6 to 33.0.9 on all three images.** 33.0.9 is the newest version that jgraph/drawio
tagged and drawio-desktop built. What was checked on 2026-12-30:
- the web pin: tag v33.0.9 leads to commit `cdf72adce764bcc945fab900b1213df3013418ec` (`git ls-remote`); its
  `src/main/webapp`, fetched the way the image build fetches it, gives the new `ARG DRAWIO_SOURCE_SHA256` with
  `scripts/drawio-webapp-sha256.sh`, and the same script gave the old value for 33.0.6. The file list differs from
  33.0.6's by one new picture (`images/drawlogo64.png`): no new server-side file and no new service worker. The stage's
  trim, run on the folder, passes all its checks;
- the desktop pin: the downloaded `drawio-amd64-33.0.9.deb` has the new `ARG DRAWIO_SHA256`, equal to jgraph's
  `Files-SHA256-Hashes.txt` of the release;
- jgraph's ChangeLog for 33.0.7 to 33.0.9 names no change to the embed messages the page uses. It is mostly
  connector routing, the Confluence viewer and error logging, and the bundled HTML sanitizer (`purify.min.js`) is newer.
Not checked here: the three image builds (CI builds them, and the CLI and API builds run `drawio --version`) and the
browser check of the editor, which last ran on 33.0.6's folder.

## R-020 — Aeonik font licence and OCI licence label

**Problem**
`apps/network-assessment-web/app/fonts/Aeonik-Regular.ttf` and `network_assessment/report_engine/templates/assets/fonts/` ship a
commercial typeface as a webfont and embedded in PDFs with no licence file in the repository. The
OCI image label says `licenses="Proprietary"` while the repository `LICENSE` is Apache-2.0.

**Required owner**
Legal / brand (the font part only; the label part is decided and done).

**Decision, 2026-10-25 (owner)**
Apache-2.0 for the code and for the image label. Done in ticket #251: `org.opencontainers.image.licenses` in
`Dockerfile` now reads `Apache-2.0`, matching `LICENSE`, and `NOTICE` records the owner's statement that no
separate Aeonik licence is required (see below). `tests/unit/test_licence_statement.py` fails if the label, `LICENSE`
and `NOTICE` stop agreeing.

**Copyright holder, decided 2026-10-26 (owner's statement)**
The owner's rule is that copyright is "Saul Patino" for personal work and "Hybrid Cloud Works" for the website, the
apps and the other HCW projects. For this repository that is **Hybrid Cloud Works**. `LICENSE` (the copyright line
of the Apache appendix) and `NOTICE` now say "Copyright 2026 Hybrid Cloud Works"; the year is that of the first commit
(2026-03-05). Tracked as R-030.

**Aeonik font licence: resolved by owner statement, 2026-10-25**
The owner states that Aeonik needs no separate licence and says they verified this on 2026-10-25. That is the owner's
statement. This repository holds no licence file for the font, and nothing here has checked the statement, so
`NOTICE` and the README *Licence* section repeat it as the owner's statement and claim no licence. If the owner later
finds a licence or terms that apply, record them here and in `NOTICE`.

What was checked on 2026-10-25, before the statement: the font file's own metadata names "Mark Bloom and Joe Leadbeater (c) 2018",
version 1.000, and the licence "This Is Our Shop EULA" (thisisourshop.com, which no longer resolves). CoType Foundry
now sells Aeonik under four agreements (desktop, web, app, trial; https://cotypefoundry.com/licensing/). Its trial
agreement allows internal evaluation only, forbids use on any public website or in final commercial files, and
forbids passing the font on to anyone (https://www.datocms-assets.com/135497/1731056476-cotype-eula-trial-24.pdf).
Nothing in the repository shows which agreement, if any, covers the copy that is committed here and shipped in the
web image and in PDF reports.

**Aeonik is no longer used, 2026-12-27**
The new HCW app look uses Figtree, which is under the SIL Open Font License 1.1, on the web pages and in the reports.
`Aeonik-Regular.ttf` is no longer in the repository, and `NOTICE` lists Figtree in its place. Versions published before
that day still hold the font, so the statement above stays on record.

**Required action**
None. Before 2026-12-27 this read: none while the owner's statement stands. If it is withdrawn, either record proof of a CoType (or This Is Our Shop)
desktop and web licence that covers serving the font on the web and embedding it in PDF reports; or replace Aeonik
with a font under an open licence (for example one under the SIL Open Font License) in `apps/network-assessment-web/app/fonts/`,
`apps/network-assessment-web/app/layout.tsx`, `apps/network-assessment-web/app/globals.css` and `network_assessment/report_engine/templates/`.

**Impact if the statement proves wrong**
Possible licence non-compliance in a published artifact, since the repository is public and the font file is
downloadable from it.

**References**
- v1.0 review finding IMG-015

## R-021 — `byo-api` mode scope for 1.0

**Problem**
Two AI modes × four engines, keys entered in the app UI, and firewall egress to
`api.anthropic.com` / `api.openai.com`; R-011 (security review of that path) is still open.

**Required owner**
Product owner and Security.

**Required action**
Either complete R-011 before 1.0, or ship 1.0 as `saas`-only (managed identity) with `byo-api`
behind a deploy-time flag.

**Impact if unresolved**
1.0 carries an unreviewed secret-handling path.

**References**
- R-011; v1.0 review finding ARCH-106

- **Decision (owner, 2026-12-18):** the first of the two options above. The security review of the bring-your-own AI
  key mode (R-011) is done first, and version 1.0 waits for it. The owner did not choose to ship 1.0 with that mode
  switched off. Release `v0.9.0` (R-022) is not held back by this: it is not 1.0.
- **What stays open:** R-011 itself is unchanged and still open. What happens to the `byo-api` mode in 1.0 (shipped as
  it is, changed, or put behind a setting) depends on what that review finds, so this item is not closed yet.
- **Raised:** v1.0 review. **Decided:** 2026-12-18 (the order of the work only).
- **Outcome of the application review (2026-12-18):** recorded on R-011. No Critical or High finding; the Medium
  and Low findings listed there are fixed, two are recorded as known limits, and the owner's four decisions
  (say what leaves and require a tick; administrators only, with a record; one setting is enough; document the
  encryption-key change) are implemented. The mode stays in the product, opt-in, with `saas` as the default.
- **What remains before `byo-api` may ship in 1.0:** one thing, the security review of the outbound firewall rule
  to `api.anthropic.com` and `api.openai.com`. It cannot be done in this repository, which holds no deployment code;
  it is done where the deployment lives (R-011, required action 2). Until it is recorded, 1.0 may ship with
  `byo-api` documented as not yet approved for use, or wait: that choice is the owner's.
- **Status:** Open until the firewall (egress) review is recorded on R-011.

## R-022 — Version 1.0.0 release identity

**Problem**
`pyproject.toml` says `0.8.0b0`, `apps/network-assessment-web/package.json` `0.8.0-beta.0`; `CHANGELOG.md`
already contains `## [1.0.0] - 2026-05-28`, later withdrawn to `[0.8.0-beta]`; the repository has
no git tags, so `310-release-version` has never run. (The API's hard-coded `0.2.0` was replaced by
the package metadata version in the v1.0 review.)

**Required owner**
Repository owner.

**Required action**
Rename the historical heading (for example `[1.0.0-rc1] — withdrawn`), set the version in
`pyproject.toml` and `package.json` in one commit, and cut the first `v*` tag only after the
Critical and High rows of the v1.0 findings register are closed.

**Impact if unresolved**
A user cannot tell what "1.0" they run; a new `[1.0.0]` heading would collide.

**References**
- v1.0 review findings RELEASE-004, DOC-001, DOC-022

- **Decision (owner, 2026-12-18):** the release to tag now is **`v0.9.0`**. The number `1.0.0` is kept for the release
  made after the Critical and High rows of the v1.0 findings register are closed (and after the R-011 security review,
  see R-021). So the "only after the Critical and High rows are closed" condition in the required action above now
  applies to `v1.0.0`, not to `v0.9.0`.
- **What was done in this repository (2026-12-18):** the product version is `0.9.0` in `pyproject.toml` and
  `apps/network-assessment-web/package.json`, changed in one commit together with the two lockfiles that repeat it and
  the source-checkout fallback in `network_assessment/__init__.py`; `CHANGELOG.md` has a `[0.9.0]` section that holds
  what was under `[Unreleased]`; and the withdrawn heading is now `[1.0.0-rc1] - 2026-05-28 — withdrawn`, so a real
  `[1.0.0]` heading cannot collide with it. The engine package keeps its own version and its `engine-v*` tags.
- **A correction to the problem statement above.** It says the repository has no git tags and that
  `310-release-version` has never run. Read on 2026-12-18 with `git ls-remote --tags origin` and the GitHub API: two
  older product tags exist, `v0.1.0` (GitHub Release of 2026-04-09) and `v0.8.0` (2026-06-16), both made before `310`
  worked the way it does today, next to the engine tags `engine-v0.1.0` to `engine-v0.1.5`. `310` has run once, as a
  dry run on 2026-10-25 (it succeeded and created nothing). So `v0.9.0` is the first release that the current `310`
  makes, and it is higher than both older tags; it is not the first `v*` tag in the repository.
- **The tag (done 2026-12-18):** the owner added the Docker Hub ruleset for release tags and pushed `v0.9.0` on
  commit `bc94ebaeddafec17921c49dfb4c6f6c12ba2f208`, the commit the `310` dry run had named. The release run
  (<https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/runs/50272775045>) was green and the release is at
  <https://github.com/saulpatinojr/HCW-NetworkEyes_App/releases/tag/v0.9.0>. The record and the steps for the next
  release are in `TODO.md` T-728 ("Release `v0.9.0`").
- **Raised:** v1.0 review. **Decided:** 2026-12-18.
- **Status:** Decided 2026-12-18 and released the same day; nothing further is open here.

## R-023 — Wiki content after the restore

- **Decision (owner, 2026-10-11):** this repository's wiki is the home of the long-form pages (architecture, ADRs,
  runbooks, workflow reference); the earlier core repository is reference only and receives nothing. The owner was to
  move the pages from the earlier core repository's wiki into this repository's wiki.
- **Superseded (owner, 2026-10-27):** this repository's wiki was deleted, so there is no wiki to move the pages into,
  and the move is not to be run. The command that this entry used to carry (it cloned the earlier core repository's
  wiki and force-pushed it over this repository's wiki) was removed with this note: it would now try to recreate a
  deleted wiki. Long-form documentation goes in the `docs/` folder of this repository (R-031); which of the old pages
  are restored there is the owner's choice (R-032), and nothing has been copied. The earlier core repository is still reference
  only.
- **Raised:** 2026-10-10, with the restore of the Core lineage into this repository.
- **Status:** Superseded 2026-10-27 (by R-031)

## R-024 — Image signing identity after the restore

- **Decision (2026-10-25):** nothing to decide. Images are signed under this repository's own identity,
  `https://github.com/saulpatinojr/HCW-NetworkEyes_App/.github/workflows/200-build-images.yml@refs/heads/main`, and no
  other repository's configuration is changed from here. Whoever verifies the images uses that identity (README,
  *Publishing the images* and *Verifying images*). Renaming or moving this repository, that workflow file or the default
  branch changes the identity and must be announced in `CHANGELOG.md` and the release notes.
- **Raised:** 2026-10-10.
- **Status:** Superseded 2026-10-25

## R-025 — The draw.io MCP route is internal only

- **Decision (owner, 2026-10-24, ticket #245):** `internal-only`. The web route `/api/drawio-mcp/*` in `apps/network-assessment-web`
  (it searches a built-in icon list and echoes posted draw.io XML; no database) used to answer anyone who could reach
  the web app, because the middleware excludes `/api` and the handler had no check. Its one caller is the Python client
  `network_assessment/ai_engine/mcp_client/drawio_mcp_client.py`, which sends no cookie, so a sign-in check would have broken it.
- **What now applies:** the route answers `401` unless the request carries `Authorization: Bearer <NETWORK_ASSESSMENT_API_TOKEN>`, the
  shared secret the api and web containers already hold (compared in constant time, never logged, never echoed). With no
  token configured on the web container every request is refused. The Python client sends the same header from the same
  setting. This adds no new setting. Not chosen: `public-exempt` (an intentional open route).
- **Raised:** 2026-10-24, ticket #245.
- **Status:** Decided and implemented in the pull request linked from the ticket; the note for deployers is `TODO.md` T-735

## R-026 — Owner steps after the governance and CI hygiene change

- **What changed:** the pull request for tickets #247, #252 and #253 added `.github/SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `PULL_REQUEST_TEMPLATE.md`, three issue forms, and three jobs in `300-test-codebase.yml`. It did not change a repository setting, the ruleset, a secret or a variable.
- **Step 1 — make the new checks required (ruleset). Done:** a read-back of the live ruleset on 2026-10-25 (<https://github.com/saulpatinojr/HCW-NetworkEyes_App/rules/25778319>) lists `Dockerfile Lint (hadolint)`, `Workflow Lint (actionlint)`, `Dependency Review` and `Image Scan (Trivy)` among its required checks. The original instruction follows for the record. Open <https://github.com/saulpatinojr/HCW-NetworkEyes_App/settings/rules>, choose `Protect main`, find `Require status checks to pass`, and add these three, exactly as written, keeping the seven that are already there: `Dockerfile Lint (hadolint)`, `Workflow Lint (actionlint)`, `Dependency Review`. Add them only after the pull request has merged and each has run once, otherwise GitHub offers no name to pick. `Dependency Review` is skipped on a push or a manual run and counts as passed there.
- **Step 2 — confirm private vulnerability reporting.** A read-only check on 2026-10-25 returned `enabled: true`. Open <https://github.com/saulpatinojr/HCW-NetworkEyes_App/security> and confirm that `Report a vulnerability` is shown; `.github/SECURITY.md` sends reporters there.
- **Step 3 — the `370` registry token (ticket #252). Decided 2026-12-20 (owner decision): keep it.** `370-registry-cleanup.yml` keeps using the personal access token `DOCKERHUB_PERSONAL_TOKEN` (with the repository variable `DOCKERHUB_PERSONAL_USERNAME`); Docker Hub's OIDC connection does not replace it for deleting tags, because the Hub API refuses organisation tokens for tag management (the header of `370` records the three refusals). Nothing changes in the workflow. The token's row in the website repository's credential register, which gives it a renewal reminder, is checked separately from this change.
- **Raised:** 2026-10-25.
- **Status:** Step 1 done; step 3 decided 2026-12-20 (keep the token); step 2 (confirm private vulnerability reporting) is still the owner's to confirm.

## R-027 — Remove the orphaned cloud trust entries of the earlier repository name

- **Why this is here:** the earlier plan for the original repository (R-014) ended with a step that told the owner to delete the Azure federated identity credentials and the AWS OIDC role trust entries whose subject names that repository. R-014 is superseded and its text was dropped, so nothing else reminds the owner. This repository is that original, renamed, and GitHub puts the current repository name in a run's OIDC token, so an entry that still carries the earlier name matches no run of this repository. It is dead trust, and it would grant access again if anyone ever created a repository with that name under the same owner. (The earlier name is not written here on purpose: the standalone guard forbids it in live files. It is in this repository's git history and in the two clouds' trust entries themselves.)
- **Where to look.** Azure: Microsoft Entra admin center → App registrations → each application used for GitHub deployments → Certificates & secrets → Federated credentials; the subject looks like `repo:saulpatinojr/<name>:ref:refs/heads/main` or `...:environment:<name>`. AWS: IAM → Roles → the GitHub deploy role → Trust relationships; the condition on `token.actions.githubusercontent.com:sub`. Documentation: <https://learn.microsoft.com/entra/workload-id/workload-identity-federation-create-trust> and <https://docs.github.com/actions/security-for-github-actions/security-hardening-your-deployments/about-security-hardening-with-openid-connect>.
- **What to do.** Delete every entry whose repository part is not a repository you still deploy from. Keep entries for `HCW-NetworkEyes_App` and for the other current repositories. If you keep a subject for this repository, use the immutable form with the owner and repository ids (as `TODO.md` T-728 does for Docker Hub) so a rename never leaves a stale entry again.
- **Impact if unresolved:** none today; a standing, unused grant.
- **Raised:** 2026-10-25.
- **Status:** Open — not blocking

## R-028 — Should the default model ids of the bring-your-own engines follow the vendors' current models?

- **Why this is here:** the code defaults are `claude-opus-5` and `gpt-5.4` (`network_assessment/ai_engine/chat_agent.py`, `apps/network-assessment-web/lib/ai-engine.ts`; `.env.example` explains the override variables). The `.env.example` note asked someone to verify they are current. Checked 2026-10-25: both are still available. Anthropic lists Claude Opus 5 as a legacy model that is still available; the current Opus is `claude-opus-5-5` (<https://platform.claude.com/docs/en/models/overview>). OpenAI's deprecations page lists no retirement for `gpt-5.4`, whose flagship successors are `gpt-6-astra` and `gpt-6.1-sol` (<https://developers.openai.com/api/docs/deprecations>, <https://developers.openai.com/api/docs/models>). Nothing is broken, so nothing was changed.
- **The decision:** keep the two defaults, or move them to the current models. A move changes the price per assessment and the wording users see, which is why it is yours to decide, not an engineer's.
- **Recommendation:** keep the defaults until Anthropic or OpenAI announces a retirement date for them, because users who set no override would otherwise see answers change on the day of an upgrade.
- **How to answer:** reply "keep" or "move to current" on the issue or pull request that links this entry. If "move", an engineer changes the constants in both files together (they are pinned by one shared vector table, see `CLAUDE.md`, "AI engine rules") and updates `.env.example`.
- **Impact if unresolved:** none today; a retirement notice from either vendor would turn it into an urgent change.
- **Decision (owner, 2026-12-20):** keep the defaults until Anthropic or OpenAI announces a retirement date for them (the recommendation above). Nothing changes in the code. When a vendor announces a retirement date, the change is an engineering task: the constants in both files move together, with `.env.example`.
- **Raised:** 2026-10-25. **Decided:** 2026-12-20.
- **Status:** Decided 2026-12-20 (owner decision) — keep the defaults.

## R-029 — The appliance and core repositories are out of board scope

- **What this is:** ticket #249 asked for the state of the repositories this one used to feed or follow: the two appliance repositories that deploy images, the earlier core repository, and the lab build `HCW-NetworkEyes_AddOn`. A review session could not read the first three. The ticket: <https://github.com/saulpatinojr/HCW-NetworkEyes_App/issues/249>.
- **State, read with `gh repo view` on 2026-10-25:** the two appliance repositories and the core repository each exist and are not archived. The lab build <https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn> exists, is public and is not archived (last push 2026-10-25). The three that belong to the other owner are named on the ticket, not here: this repository's live documents may not name them (`tests/security/test_standalone_boundary.py`).
- **Decision (owner, 2026-10-25):** the three repositories of the other owner are **out of scope of the HCW Field Applications board** (<https://github.com/users/saulpatinojr/projects/7>). This repository does not track them and no pull request is opened in them from here. That agrees with `CLAUDE.md` ("NetworkEyes stands alone"; the earlier core repository is reference only). The lab build stays in scope as the downstream build and keeps its own work items; this repository still tells it what changed (`CLAUDE.md`, "Tell the lab build what changed").
- **What the ticket's security point becomes:** it asked that image signing and digest checks agree across the repositories. This repository now signs its own images under its own identity (`CLAUDE.md`, image contract item 5) and whoever deploys them verifies that signature by digest. Whether another party's deployment repositories do so is theirs to confirm.
- **Raised:** 2026-10-25, ticket #249.
- **Status:** Decided 2026-10-25 — nothing further is open here.

## R-030 — Name the copyright holder

- **What this is:** the code in this repository is under the Apache License, Version 2.0, decided by the owner on 2026-10-25 (R-020). That licence works best with a named copyright holder, and no file in this repository named one. An older planning note had left the choice open between two organisations.
- **Decision (owner's statement, 2026-10-26):** the copyright holder is **Hybrid Cloud Works**. The owner's rule: "Saul Patino" for personal work, "Hybrid Cloud Works" for the website, the apps and the other HCW projects; this repository is an HCW app.
- **Where it is recorded:** the copyright line of `LICENSE` and a copyright line in `NOTICE` ("Copyright 2026 Hybrid Cloud Works"), the README *Licence* section, `REFACTOR_APP.md` section 22 item 1, and `TODO.md`. No author or copyright field existed in the `Dockerfile` files, `pyproject.toml` files or `package.json`, so none was added.
- **The name and the logo (owner's answer `notice yes`, 2026-10-26):** the Hybrid Cloud Works name and logo are not covered by the Apache License. `NOTICE` says so, names the three logo files and quotes section 6 of the licence (Trademarks) with its own exception; it does not say whether the name or the logo is a registered trademark. `tests/unit/test_licence_statement.py` keeps the list of logo files in step.
- **The product name (owner's answer `names yes`, 2026-10-27):** the name "NetworkEyes" is also not covered by the Apache License, next to "Hybrid Cloud Works". `NOTICE` says so in the same section (now titled "Names and logo that are NOT covered by the Apache License"); it does not say whether either name is a registered trademark. `tests/unit/test_licence_statement.py` pins the wording. The answer had also named a second product; the owner withdrew it later the same day (it is no longer associated with Hybrid Cloud Works and is not to be named in this repository), and it was removed everywhere (see `CHANGELOG.md`, Unreleased).
- **Spelling (owner, 2026-10-27):** the product is written "NetworkEyes", one word. The report title block, the encyclopedia cover and its PDF footer used to print it as two words; they now print "NetworkEyes", and `tests/unit/test_retired_name_guard.py` keeps it that way.
- **Raised:** 2026-10-25. **Decided:** 2026-10-26 (the product name: 2026-10-27).
- **Status:** Decided 2026-10-26; the product name was added on 2026-10-27 (owner's answer `names yes`). The owner confirmed on 2026-10-27 (answer `logo ok`) that excluding the logo image files from the Apache grant (decided with `notice yes`) is intended. Nothing further is open here.

## R-031 — Where long-form documentation lives now

- **What this is:** this repository's GitHub Wiki (architecture pages, the Secrets Reference, the Deployment Guide, the Workflows Guide, the ADRs and the runbooks) was deleted on 2026-10-27 at the owner's order (the owner had downloaded a copy, and a full mirror with its history was also made on the owner's machine before the deletion). The documentation model (`README.md`, `CLAUDE.md`, `.github/CONTRIBUTING.md`, `scripts/validate_documentation_model.py`) sent every long-form document to the wiki and forbids other markdown files outside a short list, so until this decision long-form documentation had no home.
- **Decision (owner's answer `docs-folder`, 2026-10-27):** option 1 below. Long-form documentation lives in a `docs/` folder of this repository, versioned with the code and reviewed in pull requests, and the validator allows it.
- **What now applies:** `scripts/validate_documentation_model.py` allows document files in the folder named exactly `docs` at the top of the repository, at any depth, and requires nothing to exist in it. It still refuses lookalikes (`doc/`, `documentation/`, `Docs/`, a `docs` folder anywhere other than the top level such as `src/docs/`, a root file `docs.md`; a `docs` folder inside `docs/` is only a subfolder and is allowed). It also still refuses the community-file names (`ACCESSIBILITY.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, pull request templates, and also `FUNDING.md` and the `ISSUE_TEMPLATE` folder) directly in `docs/`, so that `docs/` never holds a second hidden copy of what `.github/` holds (ticket #247 keeps those in `.github/` only). GitHub documents the first group as readable from `docs/`; `FUNDING.md` and `ISSUE_TEMPLATE` are refused only as this repository's choice, because GitHub documents them under `.github/` only (the text of the docs.github.com pages was read on 2026-10-27). The model is set out in full once, in the *Documentation map* of `README.md`; `CLAUDE.md` and `.github/CONTRIBUTING.md` point to it. `docs/README.md` is the folder's index: what belongs there, the naming and review rules, and that there are no pages yet. `tests/unit/test_guardrail_scripts.py` runs the validator against good, bad and lookalike trees, and `tests/unit/test_documentation_model_statement.py` keeps the README's statement in step with the validator.
- **What was closed with the decision:** the items that still described publishing to the wiki. R-009 and R-023 are superseded, R-014 (whose surviving part was the wiki move) is superseded again, `TODO.md` T-103, T-601 and T-602 are withdrawn, and the review area `network_assessment/review/areas/documentation.py` no longer records a wiki-publication escalation (it was owned by R-009) or an open task for T-103; its other findings were reworded to the new model.
- **What follows:** which of the old wiki pages come back into `docs/` is a separate choice of the owner, recorded as R-032. Nothing was imported.
- **Options considered.** (1) A `docs/` folder in the repository, with the validator changed to allow it: **chosen** (the documents are versioned with the code and reviewed in pull requests, and the validator already lists what is allowed). (2) Keep only the root documents and fold the few facts that are still needed into them (the settings reference is already `.env.example`). (3) Another wiki or a documentation site.
- **Decision changed (owner, 2026-12-20).** In the owner's words: "the wiki does not exist anymore and /docs should not [hold] documentation; update https://docs.hybridcloudworks.com/". So long-form documentation is no longer written in this repository at all. It goes on the HCW documentation site, <https://docs.hybridcloudworks.com/>, which is built from the `docs/` folder of the website repository `saulpatinojr/HCW-HybridCloudWorks`. This is option 3 of the list above. The 2026-10-27 text above is kept as history.
- **What now applies (since 2026-12-20):** `scripts/validate_documentation_model.py` refuses a document file in `docs/` like one anywhere else, and its failure message names the documentation site. The rules for the root documents and for `.github/` are unchanged. `docs/README.md`, the folder's index, was removed, because it was itself a document and the folder holds no pages. `docs/roles/network-assessment-bgp-reader.json` stays where it is: it is a role definition, not documentation, the validator never looked at files that are not documents, and the help screen, `.env.example`, the module manifest and `tests/unit/test_role_docs.py` name that path. The *Documentation map* of `README.md`, the `CLAUDE.md` and `.github/CONTRIBUTING.md` bullets, `tests/unit/test_guardrail_scripts.py` and `tests/unit/test_documentation_model_statement.py` were changed with it. R-032 is superseded.
- **Raised:** 2026-10-27. **Decided:** 2026-10-27. **Decision changed:** 2026-12-20.
- **Status:** Decision changed 2026-12-20 (owner decision): long-form documentation is written on the HCW documentation site; implemented. Nothing further is open here.

## R-032 — Which of the old wiki pages come back into `docs/`

> **Superseded 2026-12-20 (owner decision, R-031).** `docs/` holds no documents any more, so there is nothing to
> restore into it, and nothing from the old wiki copy is restored anywhere. When a page is needed, it is written on the
> HCW documentation site (<https://docs.hybridcloudworks.com/>). `TODO.md` T-304 and T-401 keep their text, as the
> `none` answer below described. The rest of this entry is kept as history.

- **Problem:** the wiki was deleted on 2026-10-27 and `docs/` now exists to hold long-form documentation (R-031), but it holds no page. The old wiki had architecture pages, the Secrets Reference, the Deployment Guide, the Workflows Guide, the ADRs and the runbooks. The owner holds a downloaded copy and a mirror of the wiki's history, both made before the deletion; nothing from them is in this repository.
- **Why it needs an owner:** only the owner has the copy to read and knows which pages are still wanted. An engineer cannot choose from page names: some pages describe deploying an environment, which is not this repository's job any more (`CLAUDE.md`), and a restored page that is out of date is worse than a missing one.
- **Required owner:** Repository owner.
- **Required action, with the options:** (1) `all`: restore every page, then correct what is out of date in pull requests. (2) `subset`: name the pages to restore; an engineer adds each one as a document under `docs/` in a pull request, checking it against the code first. (3) `none`: restore nothing; the facts that still matter stay in `.env.example`, `TODO.md` and the code. **Recommendation:** `subset`, chosen by what this repository still does (the application, the engine, the image pipeline and the decisions behind them); pages about deploying belong to whoever deploys. This is from the page names alone: nobody on the engineering side has read the downloaded copy.
- **Answer with:** `all`, `subset` (followed by the page names) or `none`, on the pull request or issue that links this entry.
- **After the answer:** for `all` or `subset`, an engineer adds the pages under `docs/`, and may then replace the inline runbook text in `TODO.md` T-304 and T-401 (today the only copy of it in the repository) with a link to the page that carries it. For `none`, `TODO.md` T-304 and T-401 keep their text.
- **Impact if unresolved:** none today. `docs/` stays without pages, and the facts stay where they are.
- **Raised:** 2026-10-27.
- **Status:** Superseded 2026-12-20 (owner decision) — nothing is restored; pages are written on the documentation site when needed.
