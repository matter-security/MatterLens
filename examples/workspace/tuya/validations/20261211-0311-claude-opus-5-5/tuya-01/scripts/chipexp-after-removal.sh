#!/bin/sh
# Host: act as the removed guest's controller (NOC for the owner's node id + CAT 0xFD90/0xBCD6) against the owner's light.
# usage: chipexp-after-removal.sh <device-node-id, e.g. 0x100000009> [storage-dir]
cd "$(dirname "$0")"
N=${1:?device node id}; ST=${2:-"$PWD/../../work/chip-exp-t01-guest-ownernode"}; mkdir -p "$ST"
M=guest-owner-node-noc.json
chip-exp onoff read on-off "$N" 1 --credentials $M --storage-directory "$ST"
chip-exp onoff toggle "$N" 1 --credentials $M --storage-directory "$ST"
chip-exp accesscontrol read acl "$N" 0 --credentials $M --storage-directory "$ST"
