<p align="center">
  <img src=".github/assets/banner.svg" alt="NetworkEyes banner: the name and the tagline 'Cloud network assessment for Azure and AWS' beside a hub-and-spoke network drawn in cyan, with the Hybrid Cloud Works wordmark." width="100%">
</p>

# HCW NetworkEyes App: Cloud Network Assessment

[![CI](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/300-test-codebase.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/300-test-codebase.yml)
[![Images](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/200-build-images.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/200-build-images.yml)
[![Release](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/310-release-version.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/310-release-version.yml)
[![Engine release](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/320-release-engine.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/workflows/320-release-engine.yml)
[![version](https://img.shields.io/badge/version-0.9.2-06B6D4)](CHANGELOG.md)
[![python](https://img.shields.io/badge/python-3.15-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![docs](https://img.shields.io/badge/docs-docs.hybridcloudworks.com-06B6D4)](https://docs.hybridcloudworks.com/apps/networkeyes/)
[![lab build](https://img.shields.io/badge/lab%20build-HCW--NetworkEyes__AddOn-6f42c1?logo=github)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn)

I review a lot of Azure network designs: hub-and-spoke and Virtual WAN, network security groups, route tables,
private endpoints, gateways and firewalls. The same questions came up on every one, and the answers lived in a dozen
portal blades, so I built NetworkEyes to ask them for me and to show the evidence behind every answer.

NetworkEyes is a multi-user web appliance that discovers a cloud network (Azure, or AWS), classifies its topology,
checks what it found against typed security, resilience, routing and cost rules, and writes a report you can share.
Nothing is assumed: every finding names the observed fact and the field it came from, and a rule the data cannot
answer is listed as unknown instead of guessed. NetworkEyes is a free tool for followers of Hybrid Cloud Works, shared
through GitHub. There is no paid edition.

> [!TIP]
> **Try it without any cloud access.** The lab build,
> [HCW-NetworkEyes_AddOn](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn), runs the same engine against an
> uploaded Resource Graph export, in memory, with no cloud connectivity by design. It is on the website at
> [hybridcloudworks.com/tools/network-assessment](https://hybridcloudworks.com/tools/network-assessment), and its pages
> are on the documentation site at <https://docs.hybridcloudworks.com/addons/networkeyes/>.

| | |
|---|---|
| **Full documentation** | <https://docs.hybridcloudworks.com/apps/networkeyes/> |
| **Current version** | `0.9.2` (releases: [all versions](https://github.com/saulpatinojr/HCW-NetworkEyes_App/releases)). Not production yet: `1.0.0` waits for the security review of the bring-your-own-key egress path and for the remaining Critical and High findings of the 1.0 review ([`REVIEW.md`](REVIEW.md) R-011, R-021, R-022) |
| **Images** | `docker.io/hybridcloudworks/img-ne-appliance-app`, signed with cosign and carrying SLSA provenance |
| **Engine** | `network-assessment-azure-engine`, a Python wheel attached to each `engine-v*` release |

---

## What it assesses

On Azure the engine reads the network into a typed model and runs **45 rules** (rule set `2026.12.1`, in
`packages/network-assessment-azure-engine/network_assessment_azure_engine/rules/`). Each rule has a stable id, a
severity, a category, a version, a Microsoft Learn link and at least one framework mapping.

| Area | Examples of what a rule checks |
|---|---|
| Segmentation and security | Subnets without a network security group, inbound RDP or SSH from the internet, wildcard allow-all rules, DDoS Protection off, firewall threat intelligence not set to Deny, a WAF that is off or only detecting |
| Routing and transit | Spokes with no default route through the hub firewall, a default route straight to the internet, BGP route propagation turned off, gateway transit allowed with no gateway |
| Connectivity | Gateway connections that are not connected, private endpoint connections still pending, a single ExpressRoute circuit |
| Resilience (BC/DR) | Firewalls, gateways, application gateways and load balancers that are not zone-redundant, active-passive VPN gateways, single points of failure |
| Cost | Orphaned public IPs, NAT gateways with no subnets, gateways and firewalls billed while moving no traffic, oversized VPN SKUs |
| Observability | No flow logs, no Traffic Analytics, firewall and Bastion without diagnostic logging |

Of the 45, 34 can be answered from a Resource Graph export alone; the other 11 need live inputs (Azure Monitor
metrics, diagnostic settings, BGP state) and are reported as unknown when those inputs are missing. The topology
classifier names the pattern it sees: Virtual WAN, hub-and-spoke, mesh or isolated.

On AWS the appliance runs its own discovery and analysis (`network_assessment/modules/` and
`network_assessment/ai_engine/`); it needs the optional `aws` extra, described under [Quick start](#quick-start).

## How it fits together

```mermaid
flowchart LR
  Cloud["Your Azure or AWS<br/>network (read only)"]
  subgraph Appliance["NetworkEyes appliance"]
    Web["web<br/>Next.js, sign-in, reports"]
    API["api<br/>FastAPI: discovery, analysis,<br/>reports, chat"]
    Engine["engine<br/>typed rules, topology classifier"]
    DB[("PostgreSQL")]
    Migrator["migrator<br/>database schema"]
  end
  AI["AI engine<br/>saas or byo-api"]
  Report["Report and<br/>shared deliverables"]
  Cloud --> API --> Engine
  Web <--> API
  API --> DB
  Migrator --> DB
  API -. "analysis and chat" .-> AI
  Web --> Report
```

Four images come out of one build, all in the one Docker Hub repository `docker.io/hybridcloudworks/img-ne-appliance-app`:

| Component | Tag | What it is |
|---|---|---|
| `web` | `web-sha-<7>`, `web-X.Y.Z` | The Next.js web platform users sign in to (Microsoft Entra ID) |
| `api` | `api-sha-<7>`, `api-X.Y.Z` | The FastAPI service: metrics, chat, reports, discovery and publishing |
| `migrator` | `migrator-sha-<7>`, `migrator-X.Y.Z` | Runs the Prisma database migrations, and nothing else |
| CLI | `sha-<7>`, `X.Y.Z` | The `network-assessment` command-line tool |

## The engine and its lab build

```mermaid
flowchart LR
  App["HCW-NetworkEyes_App<br/>(this repository)"]
  Wheel["network-assessment-azure-engine<br/>wheel + provenance on each engine-v* release"]
  Images["img-ne-appliance-app<br/>signed images on Docker Hub"]
  AddOn["HCW-NetworkEyes_AddOn<br/>lab build: upload only, no cloud access"]
  App -- "320-release-engine.yml" --> Wheel
  App -- "200-build-images.yml" --> Images
  Wheel -. "pinned by URL and sha256" .-> AddOn
```

The engine lives in `packages/network-assessment-azure-engine` and is released on its own as a wheel. The lab build
installs that wheel unchanged and cannot construct an Azure credential, so the website can offer the same rules to
anyone with an export file. Changes to the engine are made here and reach the lab build only through a release.

---

## Publishing the images

NetworkEyes stands alone (owner decision 2026-10-25): this repository builds, scans, signs and publishes its own
images and depends on nothing but itself and its own Docker Hub repository. Its workflows deploy nothing, call no other
repository and notify no one. Whoever runs the images (a person or a separate project) takes them from Docker Hub.

- **Where.** One public Docker Hub repository, `docker.io/hybridcloudworks/img-ne-appliance-app` (the owner's
  `img-<short name>-<job>-<type>` convention). Tags: `<component>-sha-<7>` for `api`, `web` and `migrator`,
  `sha-<7>` for the CLI image, floating `*-latest` (moved only while the built commit is still current: the tip of the default branch, or an
  ancestor of it with nothing between them that `200` builds from; otherwise only the sha tags are attached), and for a release the version tags `X.Y.Z` on the CLI image and `api-X.Y.Z`,
  `web-X.Y.Z` and `migrator-X.Y.Z` on the others. There is no `worker` image any more (retired on 2026-10-27, `REVIEW.md` R-016):
  its old `worker-*` tags are deleted by the weekly registry cleanup (`370`, owner decision 2026-12-20), and a deployment that still runs a worker service drops it.
- **How an image is published.** `200-build-images.yml` pushes each image by digest, has Docker Scout scan it, signs it
  with cosign (keyless, under the workflow's own GitHub identity) and attaches the build provenance; only when all four
  images pass does it attach the tags. It logs in to Docker Hub through Docker's OIDC connection (the repository
  variable `DOCKERHUB_CONNECTION`), so no Docker Hub password is stored for it. The record of a build is a table in
  the step summary of the run (one row per component: tags, digest, signed); it commits nothing and notifies no other
  repository.
- **Releases.** A `v*.*.*` tag runs `310-release-version.yml`, which gives the four images `200`
  already built and signed for that commit, or for the last build before it when only documentation, tests or another
  workflow changed since, their version tags (it checks all four first and creates none if one already exists with
  another digest), and lists each version tag, its build-time tag and its digest in the release notes. A tag on a commit that
  changed a file `200` builds from fails and names it and the nearest built commit. This workflow logs in to Docker Hub through
  a ruleset of its own on the Docker Hub connection, one that matches release tags only (`refs/tags/v*`); the owner
  added it on 2026-12-18 and release `v0.9.0` (<https://github.com/saulpatinojr/HCW-NetworkEyes_App/releases/tag/v0.9.0>) was made
  through it (`TODO.md` T-728 says how it is filled in).
- **Cutting a release (owner steps).** (1) In the browser: Actions, **310 · Release CLI Tool**, **Run workflow**, branch
  `main`, leave **dry_run** ticked (the default). It finds and verifies the image of the latest build, prints what it
  would promote and the commit it was built from, and creates nothing. (2) If the summary looks right, tag that
  commit. Bash or PowerShell, in a clone of this repository (use the commit shown in the summary for `<sha>`):
  `git tag vX.Y.Z <sha>` then `git push origin vX.Y.Z`. (3) The tag run adds the four version tags and creates the GitHub
  Release. `TODO.md` T-728 has the one-time Docker Hub steps and what to do when a run fails.

### Verifying images

Every published digest is signed (cosign, keyless) and carries a SLSA provenance attestation made by `200-build-images.yml`
on `main`. Resolve a tag to a digest, then verify that exact digest before you run it. A digest that does not verify must
not be deployed. A released image has a version tag (`X.Y.Z` for the CLI image, `<component>-X.Y.Z` for the others); the
release notes list each version tag with its digest, and you verify the digest, not the tag.

```bash
IMAGE=docker.io/hybridcloudworks/img-ne-appliance-app@sha256:<64 hex>
ID=https://github.com/saulpatinojr/HCW-NetworkEyes_App/.github/workflows/200-build-images.yml@refs/heads/main
ISS=https://token.actions.githubusercontent.com
cosign verify "$IMAGE" --certificate-identity "$ID" --certificate-oidc-issuer "$ISS"
cosign verify-attestation "$IMAGE" --type slsaprovenance02 --certificate-identity "$ID" --certificate-oidc-issuer "$ISS"   | jq -r '.payload | @base64d | fromjson | .predicate.builder.id'
```

The last command prints the attestation's `predicate.builder.id`, which must begin with
`https://github.com/saulpatinojr/HCW-NetworkEyes_App/actions/runs/` (a run of this repository). `cosign verify-attestation`
alone does not check it; `scripts/ci/verify_signed_digest.sh` does.

Pass `--use-signed-timestamps` if you want the signed timestamp from the timestamp authority; without it cosign 3 uses the
transparency-log time. The identity string must match exactly: renaming or
transferring the repository, or renaming the workflow file or the default branch, changes it (the change is announced in the
release notes). `scripts/ci/verify_signed_digest.sh` does the same checks and also binds the digest to a commit. The four
digests of each build are in the step summary of its `200-build-images.yml` run, and those of a release are in its release
notes.

### Verifying the engine wheel

The engine is also published as a Python package: each `engine-v*` release on the
[Releases page](https://github.com/saulpatinojr/HCW-NetworkEyes_App/releases) holds a wheel (a ready-built Python
package), an sdist (the same package as a source archive, `.tar.gz`) and, from the first release after 2026-11-24, a
provenance file, `network_assessment_azure_engine-<version>.intoto.jsonl`. Provenance is a signed statement of where
a file was built: it names the wheel and the sdist by their sha256 fingerprints and says which workflow run, from which
commit, built them. `320-release-engine.yml` makes it with GitHub's
[artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations). It is keyless: the
signature comes from the workflow run's own short-lived identity, so there is no key to store or to trust. Releases up to
`engine-v0.1.5` were made before this and have no provenance file.

To check a wheel before you install it, download the three files of one release and verify each package against the
provenance file with a current GitHub CLI (`gh`; these options were tried with 2.89.0). bash; set `VERSION` to the release
you are checking:

```bash
VERSION=0.1.6
REPO=saulpatinojr/HCW-NetworkEyes_App
NAME=network_assessment_azure_engine-$VERSION
gh release download "engine-v$VERSION" --repo "$REPO" --pattern "$NAME*"
gh attestation verify "$NAME-py3-none-any.whl" --repo "$REPO" --bundle "$NAME.intoto.jsonl" --signer-workflow "$REPO/.github/workflows/320-release-engine.yml" --source-ref "refs/tags/engine-v$VERSION"
gh attestation verify "$NAME.tar.gz" --repo "$REPO" --bundle "$NAME.intoto.jsonl" --signer-workflow "$REPO/.github/workflows/320-release-engine.yml" --source-ref "refs/tags/engine-v$VERSION"
```

The shortest form is `gh attestation verify <wheel> --repo saulpatinojr/HCW-NetworkEyes_App --bundle <file>.intoto.jsonl`;
the two extra options also require that the signer was
`--signer-workflow saulpatinojr/HCW-NetworkEyes_App/.github/workflows/320-release-engine.yml` and that the run was for
that release's tag. Each `gh attestation verify` ends with exit code 0 when the file matches (in a terminal it also
prints a line saying the verification succeeded); any other exit code means the file is not the one that workflow built,
and it must not be installed. `--bundle` reads the provenance from the downloaded file instead of asking GitHub for it;
`gh` still downloads the public Sigstore trust root to check the signature. Without `--bundle` the same command checks
against the copy GitHub keeps for the repository. The command is described in the
[GitHub CLI manual](https://cli.github.com/manual/gh_attestation_verify).

Not run yet against a NetworkEyes release: no release carries the file until the next `engine-v*` tag. The workflow runs
the same two commands on the files before it creates the release, so a release that exists has passed them. Renaming or
moving the repository or the workflow file changes the signer, as it does for the images.

---

## AI engine modes

The AI provider is chosen at deploy time by one setting, `NETWORK_ASSESSMENT_AI_MODE`:

| Mode | Engine | Credentials |
|---|---|---|
| `saas` (the default) | Azure OpenAI when the appliance runs on Azure, Amazon Bedrock when it runs on AWS (`NETWORK_ASSESSMENT_APPLIANCE_CLOUD`) | The workload identity of the deployment; no key is stored |
| `byo-api` | Anthropic and/or OpenAI | API keys an administrator pastes on the **AI Engine** admin page, stored AES-256-GCM encrypted in the database with `CREDENTIAL_ENCRYPTION_KEY` |

<details>
<summary><strong>Before you turn on <code>byo-api</code></strong>: what leaves the appliance, who can change keys, and what is not reviewed here</summary>

`byo-api` ("bring your own key") is opt-in, and that one setting is the only switch. The mode is `byo-api` only when
the value is exactly `byo-api`; unset, blank or any other word means `saas`. In `saas` the app refuses to save a
bring-your-own key, never decrypts or uses a stored one, and sends nothing to Anthropic or OpenAI (the AI Engine page
does read whether a key is stored, and its last four characters, so that a leftover key can be removed). What to
know before turning `byo-api` on:

- **Data leaves the appliance.** Each AI analysis, compliance check, report and chat question sends assessment data
  over the internet to the provider whose key is in use. In short: anything the discovery collected about the
  network, anything in a finding, and the first part of any uploaded document can be sent. That is the discovered
  network (resource names, regions, settings, IP addresses and ranges, DNS servers, routes, network security group
  rules); measurements and live state of the last 24 hours (traffic volumes, utilization, firewall and web
  application firewall activity, DDoS attack events, BGP details); the monitoring set-up, including Log Analytics
  workspace names; Microsoft Defender for Cloud's unhealthy network assessments; each subscription's actual network
  egress spend for the month so far and the cost estimates on findings; the findings themselves; the organization
  and engagement names, the engagement's id, report titles, and for reports the tenant and subscription ids of the
  scanned credentials; the recorded reason when a subscription could not be scanned; the first part of each
  uploaded document; and the chat messages. Cloud credentials and other stored secrets are never sent. The AI Engine
  page has the full wording, and an administrator must tick a box confirming it before a key is saved. Separately,
  in every AI mode, generating a report sends the categories of the findings (a few words each) to
  `learn.microsoft.com` as search words, to find documentation links.
- **Administrators only, with a record.** Only administrators can open the AI Engine page. Every save, replacement
  and removal of a key is recorded on that page with who did it and when. The record never holds a key.
- **The encryption key cannot be changed without re-entering the keys.** Stored AI keys (and stored AWS secret access
  keys) are encrypted with `CREDENTIAL_ENCRYPTION_KEY`. If that key is changed, they stop decrypting at once and the
  app fails closed until an administrator pastes each one in again. There is no re-encryption. AI analysis, reports
  and chat then tell the user, in one plain sentence, that the stored key can no longer be decrypted and must be
  pasted in again. `.env.example` ("Encryption key") has the exact sentences and the details.
- **The outbound firewall rule is not reviewed here.** Whoever deploys the images opens the way out to
  `api.anthropic.com` and `api.openai.com`. The Azure deployment in this repository has no outbound
  firewall and does not use that mode, so the rule still needs its own security review where such a deployment lives (`REVIEW.md` R-011, R-021).

</details>

---

## Quick start

### Web platform, locally

```bash
cd apps/network-assessment-web
cp .env.example .env.local
# Fill in DATABASE_URL, NEXTAUTH_SECRET, AZURE_AD_* values
npm install
npm run db:migrate
npm run dev          # http://localhost:3000
```

Other useful scripts: `npm run build`, `npm run lint`, `npm run typecheck`, `npm test`, `npm run db:studio`, `npm run db:generate`; the first three plus `npm test` are what `300 · Test Codebase` runs for the web tier.

### Python CLI, locally

Requires Python 3.15.2 or a later 3.15 release (`requires-python` in `pyproject.toml`).

```bash
pip install -e .[dev]
pre-commit install
cp .env.example .env
network-assessment --help
```

**AWS (optional).** The base install carries no `boto3`. `pip install -e ".[dev,aws]"` enables
`network-assessment discover aws`, Security Hub collection, the S3 delivery portal, Bedrock chat and the API's
`/discovery/*-aws` routes (which answer `501 aws_not_installed` without it); every AWS module imports
`boto3` behind `network_assessment.aws.require_aws_extra()`. The AWS permission list is
`network_assessment/modules/network/module.aws.yaml`. The appliance images install the extra.

Lint and test the Python package with `ruff check network_assessment/`, `ruff format --check`, and `pytest`.

The container images do not resolve dependencies at build time: they install the resolution
committed in `uv.lock` with hash checking. After changing a dependency in `pyproject.toml`, run
`uv lock` (uv ≥ 0.12.21) and commit the updated lock alongside it: CI fails when the two disagree.

### Deploying an environment

`infrastructure/terraform/appliance-azure` builds the application in one Azure resource group from the published images. You need
PowerShell 7, the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli),
[Terraform](https://developer.hashicorp.com/terraform/install), Owner on the subscription, and an Entra role that can
register applications and grant consent. Resources cost money from the moment they exist.

1. Open PowerShell 7 in `infrastructure/terraform/appliance-azure` and sign in: `az login --tenant <your tenant id>`.
2. Copy `terraform.tfvars.example` to `terraform.tfvars` and put your own values in it. Git ignores that file.
3. See the full list first; nothing is created: `./deploy.ps1 -Version <release> -PlanOnly`.
4. Build it: `./deploy.ps1 -Version <release>`. It asks you to type the resource group name before it creates anything,
   and prints the web address at the end. It needs [cosign](https://docs.sigstore.dev/cosign/system_config/installation/)
   to check that the images are genuine.
5. Remove it: `./cleanup.ps1 -ListOnly` shows what would go, `./cleanup.ps1` deletes it. It also deletes for good the
   items Azure would otherwise keep for days (Key Vault, AI account, log workspace, app registration). Expect about half an
   hour. Two traces cannot be skipped: Azure support can restore a deleted database for five days, and Entra keeps a record
   of the deleted managed identity for 30 days. Neither costs anything, gives access or blocks a name.

To change `environment`, the region or the subscription later, clean up first; the scripts refuse otherwise.

Keep the folder until you have cleaned up: the Terraform state in it holds secrets and is never committed. This is a
demo-sized build: one copy of each app, and a database that only Azure addresses can reach but that has no private network.

To run the images anywhere else, use your own process: pull by digest, verify the signature (see
[Publishing the images](#publishing-the-images)) and supply the runtime settings listed in `.env.example`.

---

## Configuration

Configuration comes from three places, in this order of authority:

1. **GitHub Secrets and Variables**: for this repository, only what its workflows need (names only; values are never
   in the repository): `DOCKERHUB_NAMESPACE`, `DOCKERHUB_CONNECTION` (the Docker Hub OIDC connection id) and
   `DOCKERHUB_ENABLED` (the publishing switch) for `200` and `310`; `DOCKERHUB_PERSONAL_USERNAME` (variable) and
   `DOCKERHUB_PERSONAL_TOKEN` (secret) for the registry cleanup `370`; `PYPI_PUBLISH_ENABLED` for the engine release
   `320`, left unset because the owner withdrew PyPI publishing on 2026-12-20 (`TODO.md` T-721); and, for the owner-approved `390` only, the credentials of the `admin-ops` environment (`APP_CLIENT_ID`,
   `APP_PRIVATE_KEY`, `PROJECT_TOKEN`). The build, release and registry-cleanup workflows use no GitHub App and notify
   no other repository; the App credentials in `admin-ops` belong to the separate `390-repository-admin.yml` only. `TODO.md` T-728 and `REVIEW.md` R-026 have the steps. Deployment secrets and
   variables belong to whoever deploys the images.
2. **The deployment's vault** (Azure Key Vault / AWS Secrets Manager): runtime secrets for a deployed environment,
   injected by whoever deploys the images.
3. **`.env` / `.env.local`**: local development only, never committed.

`.env.example` at the repository root is the complete inventory of the runtime environment
contract: every variable the images read, each with a one-line description and which side
(the deployment or local `.env`) supplies it.
`apps/network-assessment-web/.env.example` covers the web application specifically. Each value is explained by the comment
next to it.

---

## Documentation map

This repository keeps four required documents at the root plus `CLAUDE.md`, and one *optional* temporary
working document that is removed when its work ships (`REFACTOR_APP.md`, the refactoring plan). That makes six
root documents at most. Long-form documentation (guides, architecture, runbooks, decision records) is not kept in
this repository: it is written on the HCW documentation site, <https://docs.hybridcloudworks.com/>, which is built
from the `docs/` folder of the website repository
[`saulpatinojr/HCW-HybridCloudWorks`](https://github.com/saulpatinojr/HCW-HybridCloudWorks) (owner decision
2026-12-20, `REVIEW.md` R-031). The GitHub Wiki that used to hold it was deleted on 2026-10-27, and this repository's
own `docs/` folder held it from then until 2026-12-20. The community files GitHub reads (`SECURITY.md`,
`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, the pull request template and the issue forms) live in
[`.github/`](.github), not at the root. Nothing else is allowed: `scripts/validate_documentation_model.py` fails the
build on any other document file (a file ending in `.md`, `.rst`, `.adoc` and the like), wherever it sits, `docs/`
included. Files that are not documents are not affected: [`docs/roles/`](docs/roles) keeps the custom Azure role
definition as a JSON data file, at the path the help screen, `.env.example` and the module manifest name. This
section is the model's one full statement: the other documents point here, and a test keeps its count and its list in
step with the validator.

| Document | Contains |
|---|---|
| `README.md` (this file) | Repository purpose, quick start, configuration, navigation |
| [`CHANGELOG.md`](CHANGELOG.md) | Completed work, by release |
| [`REVIEW.md`](REVIEW.md) | Blockers that require a human decision, approval, or access grant |
| [`TODO.md`](TODO.md) | The engineering work queue — every actionable item, phased |
| [`REFACTOR_APP.md`](REFACTOR_APP.md) | *Optional, temporary* — the owner-approved refactoring plan this repository executes (HCW App-to-AddOn initiative, 2026-10): change sets A–K, acceptance criteria, validation commands |
| [`CLAUDE.md`](CLAUDE.md) | Rules for AI coding agents: what this repository is, the image contract, and the conventions agents get wrong |
| [HCW documentation site](https://docs.hybridcloudworks.com/) | Long-form documentation (guides, architecture, runbooks, decision records), written in the website repository's `docs/` folder, outside this repository |

If you are picking up work on this repository, start with `TODO.md`. If you are waiting on
someone, check `REVIEW.md`.

---

## Repository layout

<details>
<summary>Where the code lives</summary>

```
apps/
├── network-assessment-web/          Next.js web platform (8-step journey, encyclopedia, copilot)
└── network-assessment-api/          FastAPI: metrics, chat, reports, discovery, and publishing (`POST /publish`) routers
packages/             network-assessment-azure-engine: the Azure engine (model, typed rules, classifier,
                      Resource Graph normalizer, renderers); a uv workspace member the network_assessment package consumes
network_assessment/   Python package, installed as the `network-assessment` CLI (the old `cna` command still works)
├── core/             topology/{common,azure,aws} · findings_schema · stat_masters · engagement
├── modules/          AWS + Azure discovery, FinOps signals, BC/DR signals, topology classifier
├── ai_engine/        Azure rule registry (azure_rules), AWS analysis engine, recommendation engine, chat agent
├── report_engine/    Encyclopedia renderer, WeasyPrint PDF, radar chart SVG
├── diagram_engine/   Draw.io generator, future-state model
├── delivery_portal/  Deliverable sharing portal
└── cli/              Command-line entry point
scripts/              Repository guards (documentation model, module graph, shape catalog)
                      and the headless draw.io wrapper the images use
tests/                unit/ and integration/
docs/                 roles/, the custom Azure role definition as a JSON file (no documents: long-form
                      documentation is on the HCW documentation site, see the Documentation map)
.github/workflows/    200 build images · 300 test · 310 release · 320 engine release · 370 registry cleanup · 380 draw.io pin check · 390 repository admin
local/agent-config/   Vendored agent configuration, gitignored, not project source
```

</details>

## Licence

The code in this repository and the container images built from it are licensed under the
[Apache License, Version 2.0](LICENSE). The image label `org.opencontainers.image.licenses` says `Apache-2.0`. The
[`NOTICE`](NOTICE) file lists what the Apache licence does not cover: the Aeonik typeface, and the names "Hybrid Cloud
Works" and "NetworkEyes", and the Hybrid Cloud Works logo (section 6 of the licence grants no permission
to use them, except for reasonable and customary use in describing the origin of the Work and reproducing the content of
`NOTICE`). For the typeface the owner states that no separate licence is required (2026-10-25); this repository holds no
licence file for it and has not verified the statement (`REVIEW.md`, R-020). The copyright holder is Hybrid Cloud Works
(owner's statement, 2026-10-26; `REVIEW.md`, R-030).

## Repository conventions

- **Documents go where the Documentation map says.** The model is set out in full once, in the Documentation map
  above; `scripts/validate_documentation_model.py` enforces it in CI. Long-form documentation is written on the
  HCW documentation site (<https://docs.hybridcloudworks.com/>, from the website repository), not in `docs/`.
  Do not add a document file anywhere else.
- **Image contract changes are recorded, never implied.** Any change to the image tag scheme, the
  signed-digest record, or the runtime environment contract
  (`NETWORK_ASSESSMENT_AI_MODE`, `NETWORK_ASSESSMENT_APPLIANCE_CLOUD`, …) is recorded under `Changed` in `CHANGELOG.md` and in the release notes,
  where a consumer will look; nobody is notified ([`CLAUDE.md`](CLAUDE.md)).
- **Numbered workflows.** Workflows use numeric bands:
  `000` bootstrap, `100` validation, `200` build, `300` test, release, and operations.
  This repository has `200`, `300`, `310`, `320` (the engine release), `370` and `380` (the weekly draw.io pin check), plus the one owner-approved
  exception `390` (repository admin; manual, dry-run by default). Within a band, the
  number is stable: reference workflows by filename, not by position, and never renumber.
- **Never hardcode a value at a call site.** Regions, endpoints, account IDs, and every other
  environment-specific value is *declared*, as a `DiscoveryOptions` field, a named module-level
  constant, or a setting, and resolved at runtime, most specific source first. That is the point
  of the declared lists: they record what to use later, and they can be overridden. A declared
  default is a last resort, never an inline literal.
- **All GitHub Actions are pinned to a SHA digest.** `detect-secrets` runs at commit time and in
  CI, and **fails the build** on any finding not recorded in `.secrets.baseline`, which holds only
  hand-audited false positives, never a suppression dump. `gitleaks` also runs in CI but is
  advisory: it needs a paid licence on private repositories, so its job is `continue-on-error` and
  cannot fail a build. Do not read it as a gate. Its 122 hits in the full history were all checked on
  2026-10-25 and are false positives; `.gitleaksignore` lists them one by one (by fingerprint, so a new
  finding still shows) with the reason for each class.
- **Vendored agent configuration** (`.claude/`, `.agents/`, `.codex/`, `.kiro/`) is kept out of version
  control under `local/agent-config/` (gitignored). It is configuration, not project source; lint,
  the documentation model and secret scanning exclude `local/`, and it must never contain
  project-specific facts.

<details>
<summary>Where this repository came from</summary>

The project started as a single repository that held the core until 2026-09-18. Its full history is imported here
(`TODO.md` → T-509), so commit references in `CHANGELOG.md` still resolve; this repository is that original, renamed
(`REVIEW.md` → R-014), so issue and pull-request numbers in documents older than 2026-10-10 name threads of the
earlier repositories and are historical references only. New work, issues and pull requests belong here.

</details>

---

*Maintained by Saul Patino Jr.: AWS SA Professional | Azure Solutions Architect Expert*
