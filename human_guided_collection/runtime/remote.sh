#!/usr/bin/env bash
set -euo pipefail
exec ssh -o BatchMode=yes -o ConnectTimeout=20 \
  -o StrictHostKeyChecking=yes \
  -o UserKnownHostsFile=/tmp/icaisc2027_runpod_known_hosts \
  -p 40636 root@195.26.233.54 "$@"
