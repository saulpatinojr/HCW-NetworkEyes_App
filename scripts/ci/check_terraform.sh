#!/bin/sh
# Check the Azure deployment without touching Azure: formatting, validity, and the tests with stand-in providers.
# Runs inside the pinned Terraform container; called by 300-test-codebase.yml and scripts/ci/local-container-checks.sh.
# Usage: check_terraform.sh <repository root, may be read-only>
set -eu
source_dir="$1/infrastructure/terraform/appliance-azure"
work=/tmp/appliance-azure
mkdir -p "$work/tests"
# Only the tracked kinds of file: a local terraform.tfvars, state file or plan is never copied.
cp "$source_dir"/*.tf "$source_dir/.terraform.lock.hcl" "$work/"
cp "$source_dir"/tests/*.tftest.hcl "$work/tests/"
cd "$work"
terraform fmt -check -diff -recursive
terraform init -backend=false -input=false -lockfile=readonly -no-color
terraform validate -no-color
terraform test -no-color
