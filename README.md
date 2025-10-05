# Contract Management Application

A Django-based contract management system with AI-powered document analysis using RAG (Retrieval-Augmented Generation) technology. Upload contracts, automatically extract key information, and query documents using natural language.

## Features

- 📄 **Document Upload & Processing**: Support for PDF, DOCX, and TXT files
- 🤖 **AI-Powered Analysis**: Automatic answering of predefined questions using OpenAI
- 🔍 **Natural Language Queries**: Ask questions about contracts in plain English
- 📊 **Vector Search**: Powered by Milvus for efficient document retrieval
- 🎯 **Question Templates**: Define standard questions for all contracts
- 📱 **Responsive Design**: Works on desktop, tablet, and mobile devices
- ⚡ **Background Processing**: Asynchronous document processing with Celery

## Technology Stack

- **Backend**: Django 4.2, Python 3.12+
- **Database**: PostgreSQL 15+
- **Vector Database**: Milvus 2.3+
- **Task Queue**: Celery with Redis
- **AI/ML**: OpenAI API, RAG implementation
- **Frontend**: Bootstrap 5, Vanilla JavaScript
- **Document Parsing**: PyPDF2, python-docx

## Prerequisites

- Python 3.12 or higher
- PostgreSQL 15 or higher
- Redis 6.0 or higher
- Docker and Docker Compose (for Milvus)
- OpenAI API key

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd contract_app
```

### 2. Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Set Up Environment Variables

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` with your settings:
```env
DEBUG=True
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/contract_db
MILVUS_HOST=localhost
MILVUS_PORT=19530
OPENAI_API_KEY=your-openai-api-key-here
REDIS_URL=redis://localhost:6379/0
MEDIA_ROOT=./media
```

### 4. Start Required Services

Use Docker Compose to start PostgreSQL, Redis, and Milvus:

```bash
docker-compose up -d
```

Or start services manually:
- PostgreSQL on port 5432
- Redis on port 6379
- Milvus on port 19530

### 5. Set Up the Database

```bash
# Create database (if not using Docker)
createdb contract_db

# Run migrations
python manage.py migrate

# Create superuser (for admin access)
python manage.py createsuperuser

# Initialize Milvus collections
python manage.py init_milvus

# Seed default questions (optional)
python manage.py seed_questions
```

### 6. Start the Application

In separate terminals:

```bash
# Terminal 1: Start Django development server
python manage.py runserver

# Terminal 2: Start Celery worker
celery -A contract_manager worker -l info

# Terminal 3: Start Celery beat (optional, for periodic tasks)
celery -A contract_manager beat -l info
```

The application will be available at: http://localhost:8000

## Usage

### 1. Upload Contracts

1. Navigate to "Add Contract" in the sidebar
2. Enter a descriptive title
3. Drag and drop or select a contract file
4. Click "Upload Contract"

The contract will be processed in the background. You'll be redirected to the contract detail page where you can track the processing status.

### 2. View Contracts

- Go to "All Contracts" to see a list of uploaded contracts
- Use search and filters to find specific contracts
- Click on any contract to view details

### 3. Query Contracts

On the contract detail page:
1. Use the query box on the right to ask questions
2. View automatic answers to standard questions
3. See query history for reference

### 4. Manage Question Templates

1. Go to "Manage Questions" in the sidebar
2. Add new questions that will be applied to all contracts
3. Edit or deactivate existing questions
4. Reorder questions as needed

## Development

### Project Structure

```
contract_app/
├── contract_manager/      # Django project settings
├── contracts/            # Main application
│   ├── models.py        # Database models
│   ├── views.py         # View functions
│   ├── services/        # Business logic
│   │   ├── docling_parser.py  # Document parsing
│   │   ├── vector_service.py  # Embeddings & Milvus
│   │   └── rag_service.py     # RAG implementation
│   ├── templates/       # HTML templates
│   └── static/          # CSS, JavaScript
├── media/               # Uploaded files
├── requirements.txt     # Python dependencies
└── docker-compose.yml   # Service configuration
```

### Running Tests

```bash
# Run all tests
python manage.py test

# Run specific test module
python manage.py test contracts.tests.test_services

# Run with coverage
coverage run --source='.' manage.py test
coverage report
```

### Code Style

This project follows PEP 8 style guidelines. Format code using:

```bash
# Install development dependencies
pip install black flake8

# Format code
black .

# Check style
flake8
```

## API Endpoints

### Main Views

- `/` - Redirect to contracts list
- `/contracts/` - List all contracts
- `/contracts/upload/` - Upload new contract
- `/contracts/<id>/` - Contract detail view
- `/contracts/<id>/query/` - Query contract (AJAX)
- `/contracts/questions/` - Manage question templates

### Admin Interface

Access Django admin at `/admin/` with your superuser credentials.

## Configuration

### Celery Settings

Configure in `contract_manager/settings.py`:
- `CELERY_BROKER_URL`: Redis connection string
- `CELERY_RESULT_BACKEND`: Result storage backend

### Milvus Settings

- `MILVUS_HOST`: Milvus server host
- `MILVUS_PORT`: Milvus server port (default: 19530)

### OpenAI Settings

- `OPENAI_API_KEY`: Your OpenAI API key
- Model configuration in `services/rag_service.py`

## Troubleshooting

### Common Issues

1. **PostgreSQL Connection Error**
   - Ensure PostgreSQL is running
   - Check DATABASE_URL in .env
   - Verify database exists: `createdb contract_db`

2. **Milvus Connection Error**
   - Check if Milvus is running: `docker ps`
   - Verify MILVUS_HOST and MILVUS_PORT
   - Run `python manage.py init_milvus`

3. **File Upload Issues**
   - Check MEDIA_ROOT permissions
   - Verify file size < 50MB
   - Ensure correct file format

4. **Celery Not Processing Tasks**
   - Check Redis is running
   - Verify Celery worker is started
   - Check logs: `celery -A contract_manager worker -l debug`

### Logs

- Django logs: Console output or `logs/django.log`
- Celery logs: Console output or `logs/celery.log`
- Milvus logs: `docker logs milvus-standalone`

## Deployment

### Production Checklist

1. Set `DEBUG=False` in production
2. Use strong SECRET_KEY
3. Configure allowed hosts
4. Set up proper database backups
5. Use production-grade web server (Gunicorn/uWSGI)
6. Configure static file serving
7. Set up SSL/TLS certificates
8. Monitor application performance

### Docker Deployment

See `Dockerfile` and `docker-compose.prod.yml` for production deployment configuration.

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Built with [Django](https://www.djangoproject.com/)
- Vector search powered by [Milvus](https://milvus.io/)
- AI capabilities via [OpenAI](https://openai.com/)
- UI components from [Bootstrap](https://getbootstrap.com/)

## Support

For issues and questions:
- Check the [Issues](https://github.com/your-repo/issues) page
- Review the troubleshooting section
- Contact support at support@example.com