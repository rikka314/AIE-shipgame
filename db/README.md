# Database

This folder is reserved for database-related assets.

- MySQL remains the primary database.
- Connection settings are read from environment variables in `src/config/constants.py`:
  - `SHIPGAME_DB_HOST`
  - `SHIPGAME_DB_PORT`
  - `SHIPGAME_DB_USER`
  - `SHIPGAME_DB_PASSWORD`
  - `SHIPGAME_DB_NAME`

Example docker-compose service can be added later to provision MySQL if needed.
