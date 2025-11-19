# Login Credentials

## Development Server

**URL:** http://127.0.0.1:8002

## User Accounts

All users have the password: `admin123`

| Username | Email | Password | Role |
|----------|-------|----------|------|
| **admin** | ad@1.com | admin123 | **Superuser** |
| manaf | manaf909@yahoo.com | admin123 | User |
| ahmad | - | admin123 | User |
| ali | - | admin123 | User |
| shaima | abc@abc.com | admin123 | User |

## Quick Start

```bash
# Install dependencies
poetry install

# Run migrations
poetry run python manage.py migrate

# Start development server
poetry run python manage.py runserver

# Or on a different port
poetry run python manage.py runserver 8002
```

## Admin Access

- **Admin Panel:** http://127.0.0.1:8002/admin/
- **Username:** admin
- **Password:** admin123

## Features

- Idea sharing and collaboration platform
- AI-powered content generation (OpenAI/LangChain)
- Activity streams and notifications
- Team collaboration and friendship system
- Gamification features
- Event management with QR codes
- REST API support
