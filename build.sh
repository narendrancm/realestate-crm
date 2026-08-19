#!/usr/bin/env bash
# exit on error
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

# Seed database schema & demo records on deploy
python setup_postgres.py
