#!/usr/bin/env bash
set -e

FIREBASE_ENV="staging"
case $CIRCLE_BRANCH in
    "development")
        FIREBASE_ENV="dev"
        ;;
    "main")
        FIREBASE_ENV="staging"
        ;;
esac
if [ -n "$CIRCLE_TAG" ]; then
    FIREBASE_ENV="production"
fi

echo "export FIREBASE_ENV=\"${FIREBASE_ENV}\""
echo "export NODE_ENV=\"production\""
echo "export VERSION=\"${CIRCLE_TAG:-$CIRCLE_SHA1}\""
echo "export OIDC_WIP_ID=main-pool"
echo "export OIDC_WIP_PROVIDER_ID=circleci-oidc-provider"
