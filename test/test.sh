#!/bin/sh

set -e

PYTHONPATH="${PYTHONPATH:-../src}" python3 -m unittest discover -s . -p '*.py'
