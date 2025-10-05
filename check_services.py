#!/usr/bin/env python3
"""
Service health check script for Contract Management Application.
Checks if all required services are running and accessible.
"""
import os
import sys
import psycopg2
import redis
from pymilvus import connections, utility
from dotenv import load_dotenv
import requests

# Load environment variables
load_dotenv()

# ANSI color codes
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
END = '\033[0m'

def check_mark(status):
    return f"{GREEN}✓{END}" if status else f"{RED}✗{END}"

def check_postgresql():
    """Check PostgreSQL connection."""
    try:
        db_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/contract_db')
        # Parse connection string
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor()
        cursor.execute('SELECT version();')
        version = cursor.fetchone()[0]
        conn.close()
        print(f"{check_mark(True)} PostgreSQL: Connected ({version.split(',')[0]})")
        return True
    except Exception as e:
        print(f"{check_mark(False)} PostgreSQL: {str(e)}")
        return False

def check_redis():
    """Check Redis connection."""
    try:
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        r = redis.from_url(redis_url)
        r.ping()
        info = r.info()
        version = info.get('redis_version', 'Unknown')
        print(f"{check_mark(True)} Redis: Connected (v{version})")
        return True
    except Exception as e:
        print(f"{check_mark(False)} Redis: {str(e)}")
        return False

def check_milvus():
    """Check Milvus connection."""
    try:
        host = os.getenv('MILVUS_HOST', 'localhost')
        port = int(os.getenv('MILVUS_PORT', '19530'))

        connections.connect(
            alias="default",
            host=host,
            port=port
        )

        # Check if connected
        if utility.get_connection_addr('default')[0]:
            print(f"{check_mark(True)} Milvus: Connected ({host}:{port})")
            connections.disconnect("default")
            return True
        else:
            print(f"{check_mark(False)} Milvus: Not connected")
            return False
    except Exception as e:
        print(f"{check_mark(False)} Milvus: {str(e)}")
        return False

def check_openai():
    """Check OpenAI API key configuration."""
    api_key = os.getenv('OPENAI_API_KEY', '')

    if not api_key or api_key == 'your-openai-api-key-here':
        print(f"{check_mark(False)} OpenAI API: No API key configured")
        return False

    # Don't actually call the API to avoid charges, just check format
    if api_key.startswith('sk-') and len(api_key) > 20:
        print(f"{check_mark(True)} OpenAI API: API key configured")
        return True
    else:
        print(f"{check_mark(False)} OpenAI API: Invalid API key format")
        return False

def check_django():
    """Check if Django can be imported and database is migrated."""
    try:
        import django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'contract_manager.settings')
        django.setup()

        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM django_migrations")
            migration_count = cursor.fetchone()[0]

        print(f"{check_mark(True)} Django: Configured ({migration_count} migrations)")
        return True
    except Exception as e:
        print(f"{check_mark(False)} Django: {str(e)}")
        if "django_migrations" in str(e):
            print(f"  {YELLOW}→ Run 'python manage.py migrate' to create database tables{END}")
        return False

def check_media_directory():
    """Check if media directory exists and is writable."""
    media_root = os.getenv('MEDIA_ROOT', './media')

    if os.path.exists(media_root) and os.access(media_root, os.W_OK):
        print(f"{check_mark(True)} Media Directory: {media_root} (writable)")
        return True
    else:
        print(f"{check_mark(False)} Media Directory: {media_root} (not writable or doesn't exist)")
        return False

def main():
    print("Contract Management Application - Service Health Check")
    print("=" * 50)

    results = []

    # Check all services
    results.append(check_postgresql())
    results.append(check_redis())
    results.append(check_milvus())
    results.append(check_openai())
    results.append(check_django())
    results.append(check_media_directory())

    print("=" * 50)

    passed = sum(results)
    total = len(results)

    if passed == total:
        print(f"{GREEN}All services are healthy! ({passed}/{total}){END}")
        return 0
    else:
        print(f"{YELLOW}Some services need attention ({passed}/{total}){END}")
        print("\nNext steps:")
        if not results[0]:  # PostgreSQL
            print("- Start PostgreSQL or check DATABASE_URL in .env")
        if not results[1]:  # Redis
            print("- Start Redis or check REDIS_URL in .env")
        if not results[2]:  # Milvus
            print("- Start Milvus (docker-compose up -d)")
        if not results[3]:  # OpenAI
            print("- Add your OpenAI API key to .env file")
        if not results[4]:  # Django
            print("- Run 'python manage.py migrate'")
        if not results[5]:  # Media
            print("- Create media directory: mkdir -p media/contracts")
        return 1

if __name__ == "__main__":
    sys.exit(main())