#!/bin/bash

# Format all Python files using Black
black .

# Lint using Ruff
ruff .
