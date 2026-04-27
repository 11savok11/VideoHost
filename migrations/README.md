# Database Migrations

This directory contains database migration scripts for the video hosting platform.

## Running Migrations

### Apply Migrations (Create Tables)

To create all database tables:

```bash
python migrate.py upgrade
```

This will create all tables defined in the models:
- users
- channels
- videos
- subscriptions
- rooms
- room_participants
- room_invitations
- chat_messages
- advertisements
- notifications

### Revert Migrations (Drop Tables)

To drop all database tables:

```bash
python migrate.py downgrade
```

**Warning:** This will delete all data in the database!

## Migration Files

- `001_initial_schema.py` - Initial database schema with all core tables

## Database Location

The database file location depends on your configuration:
- **Development**: `instance/video_platform.db` (SQLite)
- **Testing**: In-memory SQLite database
- **Production**: PostgreSQL (configured via environment variables)

## Adding New Migrations

When adding new models or modifying existing ones:

1. Create a new migration file with a sequential number (e.g., `002_add_feature.py`)
2. Implement `upgrade()` and `downgrade()` functions
3. Document the changes in the migration file
4. Test the migration in development before applying to production

## Notes

- Always backup your database before running migrations in production
- Migrations are run automatically in the test environment
- The `db.create_all()` method creates tables based on the current model definitions
- For production, consider using Flask-Migrate (Alembic) for more advanced migration management
