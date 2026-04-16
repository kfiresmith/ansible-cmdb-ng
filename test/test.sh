#!/bin/sh

set -e

PYTHONPATH="${PYTHONPATH:-../lib:../src}" python3 -m unittest discover -s . -p '*.py'
