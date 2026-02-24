#!/usr/bin/env bash
set -e

ENV=$1
SYSTEM_NAME=$2
DRY_RUN=${3:-false}

# Read the Firebase project ID from systems.json
PROJECT_ID=$(python3 -c "
import json
with open('systems.json') as f:
    data = json.load(f)
print(data['systems']['${SYSTEM_NAME}']['projects']['${ENV}'])
")

HAS_HOSTING=$(python3 -c "
import json
with open('systems.json') as f:
    data = json.load(f)
print(data['systems']['${SYSTEM_NAME}'].get('hosting', False))
")

echo "========================================="
echo "Deployment Information"
echo "========================================="
echo "System: ${SYSTEM_NAME}"
echo "Environment: ${ENV}"
echo "Firebase Project: ${PROJECT_ID}"
echo "Has Hosting: ${HAS_HOSTING}"
echo "Dry Run: ${DRY_RUN}"
echo "========================================="

if [ "$DRY_RUN" = "true" ]; then
    echo ""
    echo "✓ DRY_RUN_MODE enabled - pipeline test successful!"
    echo "  Would deploy system: ${SYSTEM_NAME}"
    echo "  Environment: ${ENV}"
    echo "  Firebase project: ${PROJECT_ID}"
    echo ""
    echo "Skipping authentication and deployment steps."
    exit 0
fi

# In a real deployment, this would run:
# cd "systems/${SYSTEM_NAME}/functions"
# npm run build
# cd ..
# firebase deploy --project "${PROJECT_ID}" --force --non-interactive

echo ""
echo "✓ Deploy simulated successfully!"
echo ""
