# Detailed Installation Guide

## System Requirements

- **Python**: 3.11 or higher
- **OS**: Windows 10+, macOS 12+, or Ubuntu 20.04+
- **Memory**: 512 MB minimum
- **Network**: Internet access for API calls

## 1. Python Setup

### Windows
Download from python.org and ensure "Add to PATH" is checked during install.

```powershell
python --version  # Should show 3.11+
```

### macOS / Linux
```bash
python3 --version  # Should show 3.11+
```

## 2. Project Setup

```bash
git clone https://github.com/YOUR-USERNAME/lk-site-factory.git
cd lk-site-factory

# Create virtual environment
python -m venv venv

# Activate (choose your OS)
venv\Scripts\activate       # Windows PowerShell
source venv/bin/activate    # macOS / Linux

# Install dependencies
pip install -r requirements.txt
```

## 3. Supabase Setup

### Create Project
1. Go to [supabase.com](https://supabase.com) and create a free account
2. Click "New Project"
3. Choose a name and strong database password
4. Select the region closest to Brazil (South America - East)
5. Wait for the project to initialize

### Get API Keys
1. Go to **Settings** > **API**
2. Copy the **Project URL** (this is `SUPABASE_URL`)
3. Copy the **service_role** key under "Project API keys" (this is `SUPABASE_KEY`)

**Important**: Use `service_role`, not `anon`. The service role bypasses Row Level Security.

### Run Database Schema
1. Go to **SQL Editor** in your Supabase dashboard
2. Click "New Query"
3. Paste the full contents of `scripts/setup_database.sql`
4. Click "Run"
5. Verify tables were created under **Table Editor**

You should see three tables: `businesses`, `batches`, `enrichment_logs`.

## 4. Anthropic API Key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Create an account or sign in
3. Navigate to **API Keys**
4. Create a new key
5. Copy the key (starts with `sk-ant-`)

## 5. Environment Configuration

```bash
cp .env.example .env
```

Edit `.env` with your actual values:

```env
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.your-service-role-key
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
```

## 6. Verify Installation

```bash
python scripts/verify_setup.py
```

Expected output - all items should show checkmarks:
```
LK Site Factory - Setup Verification

  [check] Python 3.11+ (need 3.11+)

Dependencies:
  [check] pydantic
  [check] supabase
  [check] httpx
  ...

Environment:
  [check] SUPABASE_URL loaded
  [check] SUPABASE_KEY loaded
  [check] ANTHROPIC_API_KEY loaded

Connections:
  [check] Supabase connection

Result: X/X checks passed
```

## 7. Platform-Specific Notes

### Windows
- Use PowerShell or CMD, not Git Bash (for venv activation)
- If `lxml` fails to install, try: `pip install lxml --no-build-isolation`

### macOS (Apple Silicon)
- If `lxml` fails: `brew install libxml2 libxslt && pip install lxml`

### Linux
- Install build tools: `sudo apt-get install python3-dev libxml2-dev libxslt1-dev`

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError` | Ensure venv is activated and `pip install -r requirements.txt` completed |
| Supabase connection refused | Check `SUPABASE_URL` format and `service_role` key |
| `ValidationError` on settings | Ensure all required env vars are set in `.env` |
| `lxml` install fails | Install system XML libraries (see platform notes above) |
