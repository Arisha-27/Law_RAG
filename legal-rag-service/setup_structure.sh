#!/bin/bash

# Project Structure Setup Script
echo "Creating Legal RAG Service Project Structure..."

# Create main directories
mkdir -p app/{api,core,models,services,utils,db}
mkdir -p app/api/{endpoints,dependencies}
mkdir -p tests/{unit,integration}
mkdir -p data/{documents,embeddings,temp}
mkdir -p logs
mkdir -p scripts

# Create __init__.py files
touch app/__init__.py
touch app/api/__init__.py
touch app/api/endpoints/__init__.py
touch app/api/dependencies/__init__.py
touch app/core/__init__.py
touch app/models/__init__.py
touch app/services/__init__.py
touch app/utils/__init__.py
touch app/db/__init__.py
touch tests/__init__.py
touch tests/unit/__init__.py
touch tests/integration/__init__.py

echo "Project structure created successfully!"
echo ""
echo "Directory structure:"
tree -L 3 -I '__pycache__|*.pyc'
