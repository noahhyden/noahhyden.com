# Copy to ataegina.config.sh and edit, or run `ataegina init`; every option is in docs/configuration.md.

# Each worktree gets a stable index N; its ports are base + N.
FRONT_PORT_BASE=5173
BACK_PORT_BASE=8000

# Per-worktree logs; the index N is appended.
LOG_DIR_BASE=/tmp/ate-wt

# REGISTRY_DIR="$HOME/.config/ataegina"

# ATE_SCOPE_AUTO=1            # 0 always starts both frontend and backend

# ATE_BASE_BRANCH='dev'       # base ref that scope detection diffs against

# ATE_PORT_TOOL=lsof          # lsof|ss|proc|none

# Commands run via `sh -c`; keep them single-quoted so $FRONTEND_PORT and friends expand at run time.
FRONTEND_DIR='frontend'
FRONTEND_CMD='npx next dev -p $FRONTEND_PORT'
FRONTEND_ENV='NEXT_PUBLIC_API_BASE_URL=$BACKEND_URL'

BACKEND_DIR='backend'
BACKEND_CMD='uv run uvicorn main:app --port $BACKEND_PORT'
# BACKEND_ENV='LOG_LEVEL=debug'

# DB_NAME=myapp               # set to give each worktree its own database (postgres|mysql|sqlite via DB_KIND)

# To replace a default hook, define ate_start_*, ate_stop_*, ate_db_* or ate_doctor here.
