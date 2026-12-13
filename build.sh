#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt

if ! command -v npm >/dev/null 2>&1; then
  NODE_VERSION="${NODE_VERSION:-22.14.0}"
  ARCH="$(uname -m)"
  if [ "$ARCH" = "aarch64" ] || [ "$ARCH" = "arm64" ]; then
    NODE_ARCH="arm64"
  else
    NODE_ARCH="x64"
  fi
  echo "npm not found; installing Node.js v${NODE_VERSION} (${NODE_ARCH})..."
  curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-${NODE_ARCH}.tar.xz" -o /tmp/node.tar.xz
  mkdir -p /tmp/node
  tar -xJf /tmp/node.tar.xz -C /tmp/node --strip-components=1
  rm -f /tmp/node.tar.xz
  export PATH="/tmp/node/bin:$PATH"
fi

echo "Using node $(node -v) and npm $(npm -v)"
cd frontend
npm ci
npm run build
cd ..

if [ ! -f frontend/dist/index.html ]; then
  echo "ERROR: frontend/dist/index.html was not generated" >&2
  exit 1
fi

cd backend
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_demo_events
