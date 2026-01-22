# GitHub Enterprise Security Checklist
**Before Pushing to Repository**

**Status**: Ready for GitHub Enterprise deployment after completing this checklist  
**Last Updated**: January 22, 2026

---

## ✅ PRE-COMMIT CHECKLIST

### 🔴 CRITICAL: Search for Secrets (DO THIS FIRST!)

Run these commands in workspace root **BEFORE** any git commit:

```bash
# Search for API keys
grep -r "api_key.*=" . --include="*.py" --include="*.dart" --include="*.js" --include="*.env"

# Search for passwords
grep -r "password.*=" . --include="*.py" --include="*.dart" --include="*.js"

# Search for tokens
grep -r "token.*=" . --include="*.py" --include="*.dart" --include="*.js"

# Search for hardcoded secrets
grep -r "secret.*=" . --include="*.py" --include="*.dart" --include="*.js"

# Search for database URLs with credentials
grep -r "postgresql://.*:.*@" . --include="*.py" --include="*.dart" --include="*.js"

# Search for JWT secrets
grep -r "JWT_SECRET" . --include="*.py" --include="*.dart" --include="*.js"
```

### 🔴 FILES TO VERIFY ARE IN .gitignore

- [ ] `.env` and all `.env.*` files (except `.env.example`)
- [ ] `*.key`, `*.pem`, `*.crt`, `*.p12`, `*.pfx` files
- [ ] `*-keystore.jks` files
- [ ] `google-services.json`
- [ ] `GoogleService-Info.plist`
- [ ] `firebase-adminsdk-*.json`
- [ ] `service-account*.json`
- [ ] Database dumps: `*.sql`, `*.sqlite`, `*.dump`
- [ ] User uploads folder: `uploads/`, `media/`
- [ ] Backup folders: `backups/`, `dumps/`

### 🔴 REMOVE FROM REPOSITORY (If Present)

```bash
# Check if any secrets were committed
git log --all --full-history --source --all -- '*.env'
git log --all --full-history --source --all -- '*.pem'
git log --all --full-history --source --all -- '*.key'

# If found, MUST purge from history using BFG Repo-Cleaner:
# https://rtyley.github.io/bfg-repo-cleaner/
```

---

## 🔒 CODE SECURITY AUDIT

### **1. Environment Variables**
- [ ] All secrets use `os.getenv()` with NO default values
- [ ] `.env.example` has placeholder values only (no real credentials)
- [ ] No hardcoded `localhost`, `127.0.0.1` in production code
- [ ] Database URLs use environment variables

**Example Fix**:
```python
# ❌ WRONG
JWT_SECRET = os.getenv("JWT_SECRET", "change_me_in_production")

# ✅ RIGHT
JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET or JWT_SECRET.startswith("CHANGE_"):
    raise ValueError("JWT_SECRET must be set and cannot be placeholder")
```

### **2. Database Credentials**
- [ ] No hardcoded `POSTGRES_PASSWORD` in code
- [ ] No database connection strings with embedded credentials
- [ ] Redis password in environment variable only
- [ ] No SQL dumps in repository

### **3. API Keys & Tokens**
- [ ] No Firebase admin SDK JSON files
- [ ] No Google service account keys
- [ ] No Razorpay/Stripe keys in code
- [ ] No SMS gateway API keys
- [ ] No FCM server keys
- [ ] No DigiLocker client secrets
- [ ] No Zoho OAuth tokens

### **4. Flutter/Android Secrets**
- [ ] No `upload-keystore.jks` in `android/app/`
- [ ] No `key.properties` with signing credentials
- [ ] No `google-services.json` (Firebase Android)
- [ ] No `GoogleService-Info.plist` (Firebase iOS)

### **5. Authentication Secrets**
- [ ] No hardcoded JWT secrets
- [ ] No session secrets
- [ ] No OAuth client secrets
- [ ] No OTP secrets

---

## 📂 FILE STRUCTURE AUDIT

### **Files That MUST Be Committed**
✅ Safe to commit:
- [ ] `.gitignore` (comprehensive)
- [ ] `.env.example` (placeholders only)
- [ ] `README.md`
- [ ] All source code (`.py`, `.dart`, `.js`)
- [ ] Docker files (`Dockerfile`, `docker-compose.yml`)
- [ ] Database migrations (schema only, no data)
- [ ] API documentation
- [ ] Configuration examples

### **Files That MUST NOT Be Committed**
❌ Never commit:
- [ ] `.env` (actual secrets)
- [ ] `*.key`, `*.pem`, `*.crt` (SSL certificates)
- [ ] `*.jks` (Android keystores)
- [ ] `credentials.json`, `secrets.json`
- [ ] `*.sql`, `*.dump` (database dumps with user data)
- [ ] `uploads/`, `media/` (user-uploaded files with PII)
- [ ] `backups/`, `dumps/` (backup folders)
- [ ] `node_modules/`, `__pycache__/` (dependencies)

---

## 🛡️ SENSITIVE DATA PATTERNS TO REMOVE

### **Search and Replace Before Commit**

```bash
# Remove actual emails
sed -i 's/vani\.kunchapu@navigate-india\.com/founder@example.com/g' **/*.md

# Remove phone numbers
sed -i 's/\+91[- ]?[0-9]{10}/+91-XXXX-XXXX/g' **/*.md

# Remove Aadhaar numbers (if any)
sed -i 's/[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4}/XXXX-XXXX-XXXX/g' **/*.md
```

### **Patterns to Search For**

```bash
# Email addresses
grep -r "@navigate-india\.com" . --include="*.py" --include="*.md"

# Phone numbers
grep -r "\+91[0-9]" . --include="*.py" --include="*.md"

# Credit card test patterns
grep -r "4111111111111111" . --include="*.py"

# AWS keys
grep -r "AKIA[0-9A-Z]{16}" . --include="*.py" --include="*.env"

# Private IP addresses (if exposing internal network)
grep -r "192\.168\." . --include="*.py"
grep -r "10\.0\." . --include="*.py"
```

---

## 🔍 CODEBASE CLEANUP

### **Remove Development/Debug Code**

- [ ] Remove all `print()` debug statements (use `logger.info()` instead)
- [ ] Remove `console.log()` in Dart/Flutter
- [ ] Remove `TODO` comments with sensitive context
- [ ] Remove `FIXME` with internal business logic
- [ ] Remove commented-out credentials

### **Remove Test Data**

- [ ] No test credit card numbers (4111111111111111, etc.)
- [ ] No test phone numbers with real format
- [ ] No test email addresses with real domains
- [ ] No test Aadhaar/PAN numbers

### **Clean Documentation**

- [ ] Remove internal roadmaps from README (move to private wiki)
- [ ] Remove revenue projections (move to SUBSCRIPTION_PLANS_REVISED.md)
- [ ] Remove competitor analysis with pricing (keep generic)
- [ ] Remove team member names/emails from public docs

---

## 🚀 GITHUB ENTERPRISE SETUP

### **Repository Settings**

1. **Create Private Repository**
   - Name: `navigate-platform-production`
   - Visibility: **Private**
   - Organization: Your GitHub Enterprise org
   - Template: None

2. **Branch Protection Rules**
   - Protect `main` branch
   - Require pull request reviews (min 2 approvals)
   - Require status checks to pass
   - Require signed commits
   - Include administrators (no bypass)

3. **Secret Scanning**
   - Enable GitHub secret scanning
   - Enable push protection
   - Configure custom patterns for your API keys

4. **Access Control**
   - Owner: Founder only
   - Admin: Admin Level 4 only
   - Write: Admin Level 3 + Tech leads
   - Read: All developers

### **GitHub Actions Secrets** (for CI/CD)

Add these secrets in GitHub Settings → Secrets and variables → Actions:

```
DOCKER_HUB_USERNAME
DOCKER_HUB_TOKEN
GCP_PROJECT_ID
GCP_SERVICE_ACCOUNT_KEY
AWS_ACCESS_KEY_ID (if using AWS)
AWS_SECRET_ACCESS_KEY
POSTGRES_PASSWORD
REDIS_PASSWORD
JWT_SECRET
RAZORPAY_KEY_SECRET
FCM_SERVER_KEY
SMS_API_KEY
MAIL_PASSWORD
DIGILOCKER_CLIENT_SECRET
ZOHO_OAUTH_TOKEN
```

---

## 📝 COMMIT MESSAGE STANDARDS

### **First Commit**

```bash
git init
git add .
git commit -m "Initial commit: Navigate Platform production codebase

- All microservices (identity, fleet, negotiator, etc.)
- Flutter apps (driver-ui, customer-ui)
- Admin panel (React)
- Infrastructure (docker-compose, service registry)
- Documentation (architecture, implementation)

Security:
- All secrets removed and use environment variables
- Comprehensive .gitignore in place
- .env.example with placeholders only

NOTE: This is production code. All sensitive data is in environment
variables and NOT committed to repository."
```

### **Subsequent Commits**

Use conventional commits:
```
feat: Add tier-city pricing for subscriptions
fix: Remove hardcoded Redis URL in production_bidding.py
docs: Update architecture with bidding system fixes
security: Rotate JWT secret and remove default value
refactor: Extract database connection pooling to separate module
```

---

## 🔐 POST-PUSH SECURITY

### **Immediate Actions After First Push**

1. **Rotate All Secrets**
   - Generate new JWT_SECRET
   - Generate new ARCHITECT_ADMIN4_KEY
   - Generate new NAVIGATE_PSK
   - Generate new database passwords

2. **Verify No Secrets Exposed**
   ```bash
   # Use GitHub secret scanning results
   # Check: Settings → Security → Secret scanning alerts
   ```

3. **Enable Dependabot**
   - Settings → Security → Dependabot alerts (ON)
   - Dependabot security updates (ON)

4. **Set Up Branch Protection**
   - Require reviews from Admin Level 3+
   - Require all status checks to pass
   - No force pushes

---

## ✅ FINAL VERIFICATION SCRIPT

Run this before pushing:

```bash
#!/bin/bash
# save as: scripts/pre-push-security-check.sh

echo "🔍 Running security checks..."

# Check for common secrets
if grep -r "password.*=.*['\"]" . --include="*.py" --exclude-dir=venv --exclude-dir=node_modules | grep -v ".example" | grep -v "Field("; then
    echo "❌ Found hardcoded passwords!"
    exit 1
fi

# Check for API keys
if grep -r "api_key.*=.*['\"]" . --include="*.py" --exclude-dir=venv | grep -v ".example" | grep -v "Field("; then
    echo "❌ Found hardcoded API keys!"
    exit 1
fi

# Check for .env files
if git ls-files | grep -E "\.env$"; then
    echo "❌ .env file is being tracked!"
    exit 1
fi

# Check for keystore files
if git ls-files | grep -E "\.jks$|\.p12$"; then
    echo "❌ Keystore files are being tracked!"
    exit 1
fi

# Check for service account files
if git ls-files | grep -E "service-account.*\.json$"; then
    echo "❌ Service account files are being tracked!"
    exit 1
fi

echo "✅ All security checks passed!"
exit 0
```

Make executable:
```bash
chmod +x scripts/pre-push-security-check.sh
```

Add to `.git/hooks/pre-push`:
```bash
#!/bin/bash
./scripts/pre-push-security-check.sh
```

---

## 📊 SECURITY AUDIT SUMMARY

**Before pushing to GitHub Enterprise, verify:**

| Category | Status | Action Required |
|----------|--------|-----------------|
| Environment variables | ⬜ | Review all `os.getenv()` calls |
| .gitignore coverage | ⬜ | Verify all sensitive patterns |
| Hardcoded credentials | ⬜ | Search and remove |
| Database dumps | ⬜ | Delete all .sql files |
| User uploads | ⬜ | Delete uploads/ folder |
| API keys in code | ⬜ | Move to environment |
| Flutter keystores | ⬜ | Remove .jks files |
| Firebase config | ⬜ | Remove google-services.json |
| Documentation cleanup | ⬜ | Remove sensitive business data |
| .env.example only | ⬜ | Verify placeholders |

---

## 🚨 IF SECRETS ARE ALREADY COMMITTED

**STOP! Do not push to GitHub!**

1. **Purge from Git history** using BFG Repo-Cleaner:
   ```bash
   # Install BFG
   brew install bfg  # macOS
   # or download from https://rtyley.github.io/bfg-repo-cleaner/
   
   # Backup repository
   cp -r . ../navigate-platform-backup
   
   # Remove .env files from history
   bfg --delete-files .env
   
   # Remove keystore files
   bfg --delete-files '*.jks'
   
   # Clean up
   git reflog expire --expire=now --all
   git gc --prune=now --aggressive
   ```

2. **Rotate ALL compromised secrets** immediately

3. **Verify clean**:
   ```bash
   git log --all --full-history -- '*.env'
   # Should return no results
   ```

---

## ✅ READY FOR GITHUB ENTERPRISE

Once all checkboxes are marked:

```bash
# Initialize repository
git init

# Add remote
git remote add origin https://github.example.com/your-org/navigate-platform.git

# Initial commit
git add .
git commit -m "Initial commit: Navigate Platform production codebase"

# Push to main
git branch -M main
git push -u origin main

# Create develop branch
git checkout -b develop
git push -u origin develop
```

**Repository is now secure and ready for team collaboration!** 🎉
