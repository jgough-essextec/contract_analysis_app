#!/bin/bash

# Contract Management Application - Development Setup Script
# This script sets up the development environment for the contract management app

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

echo "==================================="
echo "Contract Management App Setup"
echo "==================================="
echo ""

# Check if Python 3.12+ is installed
print_status "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.12"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    print_error "Python 3.12 or higher is required (found $python_version)"
    exit 1
fi
print_status "Python $python_version found"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    print_status "Creating virtual environment..."
    python3 -m venv venv
else
    print_warning "Virtual environment already exists"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip

# Install requirements
print_status "Installing Python dependencies..."
pip install -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_status "Creating .env file from example..."
    cp .env.example .env
    print_warning "Please edit .env file with your configuration (especially OPENAI_API_KEY)"
else
    print_warning ".env file already exists"
fi

# Check if Docker is installed
if command -v docker &> /dev/null; then
    print_status "Docker is installed"

    # Ask if user wants to start services
    read -p "Do you want to start PostgreSQL, Redis, and Milvus using Docker? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "Starting services with Docker Compose..."
        docker-compose up -d

        # Wait for services to be ready
        print_status "Waiting for services to be ready..."
        sleep 10

        # Check if services are running
        if docker-compose ps | grep -q "Up"; then
            print_status "Services are running"
        else
            print_error "Some services failed to start. Check docker-compose logs"
        fi
    fi
else
    print_warning "Docker not found. Please install PostgreSQL, Redis, and Milvus manually"
fi

# Run database migrations
read -p "Do you want to run database migrations? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Running database migrations..."
    python manage.py migrate
fi

# Initialize Milvus
read -p "Do you want to initialize Milvus collections? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Initializing Milvus collections..."
    python manage.py init_milvus || print_warning "Milvus initialization failed - make sure Milvus is running"
fi

# Seed default questions
read -p "Do you want to seed default questions? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Seeding default questions..."
    python manage.py seed_questions
fi

# Create superuser
read -p "Do you want to create a superuser for Django admin? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Creating superuser..."
    python manage.py createsuperuser
fi

# Collect static files
print_status "Collecting static files..."
python manage.py collectstatic --noinput

echo ""
echo "==================================="
echo "Setup Complete!"
echo "==================================="
echo ""
echo "Next steps:"
echo "1. Edit .env file with your configuration (especially OPENAI_API_KEY)"
echo "2. Start the Django development server: python manage.py runserver"
echo "3. Start Celery worker: celery -A contract_manager worker -l info"
echo "4. Visit http://localhost:8000"
echo ""
echo "For more information, see README.md"