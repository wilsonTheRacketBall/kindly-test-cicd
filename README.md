# kindly-test-cicd

Test repository for validating CircleCI CI/CD pipeline configuration.

## Purpose

This repository tests the CircleCI pipeline logic from kindly-plugins-v2:
- Dynamic config generation based on changed files
- Per-system build/lint/test jobs
- Manual approval gates for deployment
- Multi-system deployment control

## Structure

- `systems/shopify/` - Test system 1
- `systems/dixa/` - Test system 2 (with hosting)
- `.circleci/` - CircleCI configuration
- `systems.json` - System registry with project mappings
- `scripts/deploy.sh` - Deployment script (simulated)

## Testing

1. Make changes to a system (e.g., `systems/shopify/functions/src/index.js`)
2. Push to a branch
3. CircleCI will detect changes and run jobs for that system only
4. Approval gates will appear for manual deployment control
