"""Placeholders for the ``terraform-azure`` and ``terraform-aws`` areas.

The production-readiness review audited the Terraform that used to live under
``infra/terraform/`` in this repository. That layer left this repository with
``TODO.md`` T-504. A new, smaller Azure root was added on 2026-12-26
(``infrastructure/terraform/appliance-azure``, T-750); its checks are the CI job
``Terraform (fmt, validate, test)``, not this review. The gated escalations the Terraform carried (AWS account,
state backend, OIDC role, certificates, Bedrock opt-in, runtime secrets; the
Azure live-acceptance sign-off) are not tracked here.

The two areas stay in :data:`~readiness_review.model.AREAS` — the closed set is part
of the design — so each is represented in the consolidated plan by exactly one
``INFORMATIONAL`` record stating where its review now happens. Nothing here
reads a path.
"""

from __future__ import annotations

from readiness_review.model import Finding, Severity

#: Subject prefixes of the two records. They name the deployment layer, not a repository: this repository does
#: not depend on, call or mirror to any repository that deploys its images.
AZURE_DEPLOYMENT_LAYER = "azure-deployment-layer"
AWS_DEPLOYMENT_LAYER = "aws-deployment-layer"


def terraform_relocated_findings() -> list[Finding]:
    """Return the one relocation record per Terraform area."""
    return [
        Finding(
            area="terraform-azure",
            severity=Severity.INFORMATIONAL,
            proposed_action=(
                "The Azure Terraform this review audited left with the "
                "deployment layer (TODO.md T-504). The demo-sized Azure root "
                "in infrastructure/terraform/appliance-azure (TODO.md T-750) "
                "is checked by the Terraform job of 300-test-codebase; "
                "whoever runs any other deployment reviews their own Terraform "
                "and owns its live-acceptance sign-off."
            ),
            dedup_key="terraform-azure:relocated-to-appliance",
            subject=f"{AZURE_DEPLOYMENT_LAYER}:infra/terraform",
        ),
        Finding(
            area="terraform-aws",
            severity=Severity.INFORMATIONAL,
            proposed_action=(
                "The AWS Terraform review left with the deployment layer: this "
                "repository holds no AWS Terraform "
                "(TODO.md T-504), so there is nothing here to review. Whoever "
                "deploys the images reviews the AWS Terraform and owns the "
                "gated escalations (account, state backend, OIDC role, "
                "certificates, Bedrock opt-in, runtime secrets)."
            ),
            dedup_key="terraform-aws:relocated-to-appliance",
            subject=f"{AWS_DEPLOYMENT_LAYER}:infra/terraform",
        ),
    ]
