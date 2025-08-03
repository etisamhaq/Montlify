# Montlify - 100+ AI Tools Platform

Montlify is a comprehensive platform offering 100+ AI tools for just $5/month with unlimited usage. Access writing, education, research, and productivity tools all in one place. Built with Django, React, and powered by Groq AI.

## Features

### Writing Tools
- **AI Paraphrasing** - Multiple modes (formal, creative, simple)
- **Grammar & Style Checker** - Fix errors and improve writing
- **Essay Writer** - Generate structured essays on any topic
- **Content Improver** - Enhance clarity and engagement
- **Text Summarizer** - Condense long texts
- **Plagiarism Checker** - Ensure content originality
- **Writing Improver** - Enhance writing style and clarity

### Education Tools
- **Citation Generator** - APA, MLA, Chicago, Harvard styles
- **Flashcard Creator** - Convert study material to flashcards
- **Quiz Generator** - Create multiple-choice quizzes
- **Outline Generator** - Structure essays and reports

### Research & Analysis
- **Smart Research Assistant** 🆕 - Comprehensive multi-source research
  - Academic paper analysis
  - News aggregation
  - Web content synthesis
  - Knowledge graph generation
  - Fact extraction with confidence scoring
  - Export to PDF/Word/Markdown

### Additional Features
- **Language Translation** - 20+ languages
- **Tone Analyzer** - Analyze text emotion and tone
- **Title Generator** - Create catchy headlines
- **Real-time Collaboration** - Work together on documents
- **Version History** - Track document changes
- **Voice Input** - Dictate your content

## Technology Stack

### Backend
- Python 3.11
- Django 5.0
- Django REST Framework
- PostgreSQL
- Redis
- Celery
- Groq AI API
- Polar Payment Integration
- BeautifulSoup4 & Newspaper3k (Web scraping)
- NetworkX (Knowledge graphs)

### Frontend
- React 18
- TypeScript
- Material-UI
- Tailwind CSS
- Framer Motion
- React Query
- Zustand State Management

### Infrastructure
- Docker & Docker Compose
- Nginx
- GitHub Actions CI/CD
- Let's Encrypt SSL

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Git
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### Local Development

1. Clone the repository:
```bash
git clone https://github.com/yourusername/ai-writing-platform.git
cd ai-writing-platform
```

2. Copy environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Start services with Docker:
```bash
docker-compose -f docker-compose.dev.yml up
```

4. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/api
- Admin Panel: http://localhost:8000/admin

### Manual Setup (Without Docker)

#### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python init_db.py
python manage.py runserver
```

#### Frontend Setup
```bash
cd frontend
npm install
npm start
```

## API Documentation

API documentation is available at:
- Swagger UI: http://localhost:8000/api/swagger/
- ReDoc: http://localhost:8000/api/redoc/

### Authentication
The API uses JWT authentication. Include the token in the Authorization header:
```
Authorization: Bearer <your-token>
```

### Key Endpoints
- `POST /api/auth/register/` - User registration
- `POST /api/auth/login/` - User login
- `GET /api/tools/` - List all tools
- `POST /api/tools/{tool_slug}/use/` - Use a specific tool
- `GET /api/documents/` - List user documents
- `POST /api/payments/subscription/create/` - Create subscription

## Deployment

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for detailed production deployment instructions.

### Quick Deploy with Docker

```bash
# Build and start services
docker-compose up -d

# Run migrations
docker-compose exec backend python manage.py migrate

# Create superuser
docker-compose exec backend python manage.py createsuperuser

# Initialize data
docker-compose exec backend python init_db.py
```

## Environment Variables

Key environment variables (see `.env.example` for full list):

- `SECRET_KEY` - Django secret key
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `GROQ_API_KEY` - Groq API key for AI features
- `POLAR_ACCESS_TOKEN` - Polar API token for payments
- `SENDGRID_API_KEY` - SendGrid API key for emails

## Testing

### System Test Suite
```bash
# Run comprehensive system tests
docker-compose -f docker-compose.dev.yml exec backend python test_system.py
```

### Backend Tests
```bash
cd backend
python manage.py test
```

### Frontend Tests
```bash
cd frontend
npm test
```

### AI Tools Test
```bash
docker-compose -f docker-compose.dev.yml exec backend python test_tools.py
```

### Troubleshooting

#### Clear Redis Cache (Rate Limit Issues)
If you encounter "too many requests" errors during login/register:

```bash
# Method 1: Using Django management command
docker-compose -f docker-compose.dev.yml exec backend python manage.py clear_cache

# Method 2: Clear only rate limits
docker-compose -f docker-compose.dev.yml exec backend python manage.py clear_cache --stats
docker-compose -f docker-compose.dev.yml exec backend python manage.py clear_cache  # clears only rate limits

# Method 3: Clear ALL cache (use with caution)
docker-compose -f docker-compose.dev.yml exec backend python manage.py clear_cache --all

# Method 4: Direct script
docker-compose -f docker-compose.dev.yml exec backend python clear_cache.py clear-rate-limits
```

Current rate limits:
- Login: 10 requests per 5 minutes
- Register: 15 requests per hour
- API endpoints: 100 requests per minute (default)

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Style
- Backend: Follow PEP 8, use Black formatter
- Frontend: Follow ESLint configuration, use Prettier

## Project Structure

```
montlify/
├── backend/
│   ├── accounts/         # User authentication
│   ├── api/             # API configuration
│   ├── core/            # Django settings
│   ├── payments/        # Polar payment integration
│   ├── tools/           # AI tools implementation
│   ├── research/        # Research assistant module
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── pages/       # Page components
│   │   ├── services/    # API services
│   │   ├── store/       # State management
│   │   └── App.tsx
│   └── package.json
├── docker-compose.yml
├── nginx/
├── scripts/             # Deployment scripts
└── docs/               # Documentation
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

- Documentation: [docs/](docs/)
- Issues: [GitHub Issues](https://github.com/etisamhaq/Montlify-AI-Tools/issues)
- Email: support@montlify.com

## Production Status

The system is feature-complete and ready for production deployment. See [PRODUCTION_CHECKLIST.md](PRODUCTION_CHECKLIST.md) for deployment requirements and status.

### Key Features Status:
- ✅ 14 AI Writing Tools implemented
- ✅ Smart Research Assistant with knowledge graphs
- ✅ Payment integration with Polar
- ✅ User authentication and authorization
- ✅ Asynchronous task processing with Celery
- ✅ Export functionality (PDF, Word, Markdown)
- ✅ Comprehensive test suite

## Acknowledgments

- Groq for providing the AI API
- Polar for payment processing
- All contributors and open-source projects used