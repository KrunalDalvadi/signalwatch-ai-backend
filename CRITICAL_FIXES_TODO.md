# SignalWatch AI Backend - Action Items & Code Fixes

## 🔴 CRITICAL FIXES (FIX IMMEDIATELY)

### 1. CRITICAL: Implement Report Worker
**Status:** ❌ NOT IMPLEMENTED  
**File:** Missing - create `/app/workers/report_worker.py`  
**Issue:** Reports are queued to Redis but never processed

**Current Flow:**
```
User clicks "Generate Report" 
  → Report created with status="processing"
  → Queued to Redis
  → ❌ NO WORKER PROCESSES IT - STUCK FOREVER
```

**Fix Required:**
```python
# app/workers/report_worker.py (NEW FILE)
import json
from app.core.redis_client import redis_client
from app.database.session import SessionLocal
from app.services.report_engine import generate_weekly_report

def start_report_worker():
    """
    Continuously consume from report_queue and process reports
    """
    while True:
        try:
            # Get from queue
            result = redis_client.blpop("report_queue", timeout=5)
            if not result:
                continue
            
            queue_name, job_json = result
            job = json.loads(job_json)
            report_id = job["report_id"]
            org_id = job["org_id"]
            
            db = SessionLocal()
            try:
                print(f"📊 Processing report {report_id}")
                report = generate_weekly_report(db, org_id)
                print(f"✅ Report {report_id} processed")
            finally:
                db.close()
                
        except Exception as e:
            print(f"❌ Report worker error: {e}")

if __name__ == "__main__":
    start_report_worker()
```

**Then update `main.py`:**
```python
# In app lifespan, also start report worker
from app.workers.report_worker import start_report_worker

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start scheduler
    start_scheduler()
    print("✅ Scheduler started")
    
    # Start report worker in background
    import threading
    worker_thread = threading.Thread(target=start_report_worker, daemon=True)
    worker_thread.start()
    print("✅ Report worker started")
    
    yield
    print("Application shutdown")
    close_browser()
```

---

### 2. CRITICAL: Fix AI Insight Generation Integration
**Status:** ❌ NOT INTEGRATED  
**File:** `/app/services/process_snapshot.py`  
**Issue:** Diff stored but signals never created, so dashboard is empty

**Current Code (lines ~80-95):**
```python
if last:
    try:
        diff_result = process_and_store_diff(
            old_snapshot=last,
            new_snapshot=new_snapshot,
        )
        print(" Diff pipeline result:", diff_result)
    except Exception as e:
        print("⚠️ Diff/AI failed but snapshot stored:", e)
```

**Problem:** `process_and_store_diff()` stores diff but NEVER generates AI insight!

**Fix Required:**
```python
# In process_snapshot.py, update the code:

def save_snapshot(data_source_id: int):
    db = get_session()
    try:
        # ... existing code ...
        
        if last:
            try:
                # Call the full pipeline
                from app.services.process_diff import process_and_store_diff
                
                diff_result = process_and_store_diff(
                    old_snapshot=last,
                    new_snapshot=new_snapshot,
                )
                
                # CRITICAL FIX: Generate AI insight and signal
                if diff_result and "diff_id" in diff_result:
                    from app.services.process_ai_insight import process_ai_insight
                    from app.database.models.data_source import DataSource
                    
                    org_id = data_source.project.organization.id
                    diff_id = diff_result["diff_id"]
                    
                    # This will create AIInsight, Signal, and send notifications
                    insight_result = process_ai_insight(
                        db=db,
                        diff_id=diff_id,
                        org_id=org_id,
                    )
                    print(f"✅ AI Insight created: {insight_result}")
                
            except Exception as e:
                print(f"⚠️ Diff/AI pipeline failed: {e}")
                # Still keep snapshot - it's valuable data
                
    finally:
        db.close()
```

**Also update `process_diff.py`:**
```python
# At end of process_and_store_diff function, return diff_id
def process_and_store_diff(old_snapshot, new_snapshot):
    # ... existing code ...
    
    db = get_session()
    try:
        diff_repo = DiffRepository()
        stored_diff = diff_repo.create(
            db=db,
            old_snapshot_id=old_snapshot.id,
            new_snapshot_id=new_snapshot.id,
            data_source_id=old_snapshot.data_source_id,
            diff_data=diff_data,
        )
        
        return {
            "status": "diff_stored",
            "diff_id": stored_diff.id,  # ← RETURN THIS
        }
    finally:
        db.close()
```

---

### 3. CRITICAL: Fix Browser Lifecycle Memory Leak
**Status:** ⚠️ RISKY PATTERN  
**File:** `/app/scrapers/page_scraper.py`  
**Issue:** Global browser state causes memory leaks under concurrent load

**Current Code:**
```python
_playwright = None
_browser = None

def get_browser(proxy=None):
    webkit, browser = sync_playwright().start()
    browser = playwright.chromium.launch(**launch_args)
    return playwright, browser

def scrape_page(url, ...):
    playwright, browser = get_browser()
    # ... use browser ...
    context.close()
    browser.close()  # ← Sometimes not called if exception!
    playwright.stop()
```

**Fix Required - Use Context Manager:**
```python
from contextlib import contextmanager
from playwright.sync_api import sync_playwright, TimeoutError

@contextmanager
def get_browser_context(proxy=None):
    """
    Safely manage Playwright browser lifecycle
    """
    playwright = None
    browser = None
    
    try:
        playwright = sync_playwright().start()
        
        launch_args = {"headless": True}
        if proxy:
            launch_args["proxy"] = proxy
        
        browser = playwright.chromium.launch(**launch_args)
        yield browser
        
    finally:
        # Guaranteed cleanup
        if browser:
            try:
                browser.close()
            except Exception as e:
                print(f"Error closing browser: {e}")
        
        if playwright:
            try:
                playwright.stop()
            except Exception as e:
                print(f"Error stopping playwright: {e}")

def scrape_page(url, proxy=None, respect_robots=True):
    """Scrape a single page with proper resource cleanup"""
    
    if respect_robots:
        if not is_allowed_by_robots(url):
            raise Exception(f"Blocked by robots.txt: {url}")
    
    # Use context manager - guaranteed cleanup!
    with get_browser_context(proxy) as browser:
        context = browser.new_context(user_agent=random.choice(USER_AGENTS))
        try:
            page = context.new_page()
            
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            
            remove_noise(page)
            
            title = page.title()
            content = page.locator("body").inner_text()
            
            return {
                "url": url,
                "title": title,
                "content": normalize_text(content),
            }
        finally:
            context.close()  # Cleanup context in finally block
```

---

### 4. CRITICAL: Standardize Session Management
**Status:** ⚠️ INCONSISTENT PATTERNS  
**Files:** Multiple files using different patterns  
**Issue:** Connection pool exhaustion, resource leaks

**Current Issues:**
- Some files: `db = SessionLocal()`
- Some files: `db = get_session()`
- Some routes: `Depends(get_session)`
- Missing: `db.close()` in error paths

**Fix Required - Create Context Manager:**
```python
# Update database/session.py

from contextlib import contextmanager
from sqlalchemy.orm import Session

# ... existing code ...

@contextmanager
def get_db_session():
    """
    Context manager for database sessions
    Guarantees cleanup on exception
    
    Usage:
        with get_db_session() as db:
            user = db.query(User).first()
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()  # Auto-commit
    except Exception:
        db.rollback()  # Rollback on error
        raise
    finally:
        db.close()  # Always close
```

**Update all background jobs:**
```python
# jobs/daily_crawl_runner.py - BEFORE
def run_daily_crawl():
    db: Session = SessionLocal()  # ❌ Not guaranteed to close
    try:
        data_sources = db.query(DataSource).all()
        # ... process ...
    finally:
        db.close()

# jobs/daily_crawl_runner.py - AFTER  
from app.database.session import get_db_session

def run_daily_crawl():
    with get_db_session() as db:  # ✅ Auto cleanup
        data_sources = db.query(DataSource).filter(DataSource.is_active).all()
        # ... process ...
        # db.close() called automatically
```

---

## 🟠 HIGH PRIORITY FIXES

### 5. HIGH: Add Data Source Status Tracking
**Status:** ⚠️ PARTIALLY IMPLEMENTED  
**Files:** `/app/jobs/daily_crawl_runner.py`, `/app/services/process_snapshot.py`  
**Issue:** When crawl fails, users don't know why

**Current Code:**
```python
# daily_crawl_runner.py
for ds in data_sources:
    try:
        process_snapshot(data_source_id=ds.id)
    except Exception as e:
        print(f"Scan failed for {ds.url}: {e}")
        # ❌ Data source status never updated!
```

**Fix Required:**
```python
# First, verify DataSource model has these fields (it should):
# last_crawled_at, last_status, error_message

# Update daily_crawl_runner.py
from datetime import datetime

def run_daily_crawl():
    with get_db_session() as db:
        data_sources = db.query(DataSource).filter(
            DataSource.is_active == True
        ).all()
        
        if not data_sources:
            print("⚠️ No active data sources")
            return
        
        for ds in data_sources:
            print(f"🔎 Crawling {ds.url}")
            
            try:
                # Mark as crawling
                ds.last_status = "crawling"
                db.commit()
                
                # Perform crawl
                process_snapshot(data_source_id=ds.id)
                
                # Mark success
                ds.last_status = "success"
                ds.last_crawled_at = datetime.utcnow()
                ds.error_message = None
                
            except Exception as e:
                print(f"❌ Crawl failed: {e}")
                
                # Mark failure
                ds.last_status = "failed"
                ds.error_message = str(e)[:500]  # Truncate
                ds.last_crawled_at = datetime.utcnow()
            
            db.commit()  # Commit individual update
        
        print("✅ Crawl cycle completed")
```

---

### 6. HIGH: Implement Robots.txt Compliance Toggle
**Status:** ⚠️ NOT IMPLEMENTED  
**Files:** `/app/database/models/data_source.py`, `/app/scrapers/page_scraper.py`  
**Issue:** Spec requires toggle, not implemented

**Current Model:**
```python
class DataSource(Base):
    # ... fields ...
    # ❌ Missing: respect_robots field
```

**Fix Required:**

Step 1: Add field to model:
```python
# data_source.py
class DataSource(Base):
    __tablename__ = "data_sources"
    
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    url = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    type = Column(String, default="page")
    frequency = Column(String, default="daily")
    
    # ✅ ADD THESE:
    respect_robots = Column(Boolean, default=True)  # Toggle compliance
    crawl_delay_ms = Column(Integer, default=1000)  # Time between requests
    
    last_crawled_at = Column(DateTime, nullable=True)
    last_status = Column(String, default="idle")
    error_message = Column(String, nullable=True)
```

Step 2: Update scraper to use it:
```python
# page_scraper.py
def scrape_page(url, proxy=None, respect_robots=True, crawl_delay_ms=0):
    """
    Scrape with compliance options
    """
    if respect_robots:
        if not is_allowed_by_robots(url):
            raise Exception(f"Blocked by robots.txt: {url}")
        
        # TODO: Parse and enforce crawl-delay from robots.txt
        # For now, use the crawl_delay_ms parameter
    
    import time
    if crawl_delay_ms > 0:
        time.sleep(crawl_delay_ms / 1000.0)
    
    with get_browser_context(proxy) as browser:
        # ... rest of scraping code ...
```

Step 3: Use in process_snapshot:
```python
# process_snapshot.py
def save_snapshot(data_source_id: int):
    with get_db_session() as db:
        data_source = DataSourceRepository.get_by_id(db, data_source_id)
        
        # Use data source settings
        scraped = scrape_page(
            data_source.url,
            respect_robots=data_source.respect_robots,  # ← Use setting
            crawl_delay_ms=data_source.crawl_delay_ms,  # ← Use setting
        )
```

---

### 7. HIGH: Add Missing Input Validation
**Status:** ⚠️ INSUFFICIENT VALIDATION  
**Files:** Multiple API routes  
**Issue:** Routes accept data without proper validation

**Example Issues:**
```python
# projects.py
@router.post("/projects")
def create_project(
    payload: ProjectCreate,
    # ✅ Pydantic validates structure
    # ❌ But doesn't validate:
    # - Tags contains malicious content?
    # - Domain is valid URL format?
```

**Fix Required - Add Validation:**
```python
# Create schemas/validation.py
from pydantic import BaseModel, validator, HttpUrl

class ProjectCreate(BaseModel):
    name: str
    domain: str
    tags: Optional[str] = None
    
    @validator('name')
    def validate_name(cls, v):
        if not v or len(v) < 1:
            raise ValueError('Project name required')
        if len(v) > 255:
            raise ValueError('Project name too long')
        if any(char in v for char in ['<', '>', '"', "'"]):
            raise ValueError('Invalid characters in name')
        return v.strip()
    
    @validator('domain')
    def validate_domain(cls, v):
        if not v:
            raise ValueError('Domain required')
        # Basic domain validation
        if '.' not in v:
            raise ValueError('Invalid domain format')
        return v.strip().lower()
    
    @validator('tags')
    def validate_tags(cls, v):
        if v and len(v) > 500:
            raise ValueError('Tags too long')
        return v
```

---

### 8. HIGH: Fix Error Handling Consistency
**Status:** ⚠️ INCONSISTENT  
**Files:** Many service files  
**Issue:** Some functions return dict, others raise exception

**Current Problems:**
```python
# Inconsistent error patterns

# Pattern 1: Return error dict
def some_function():
    if error:
        return {"error": "message"}

# Pattern 2: Raise exception
def other_function():
    if error:
        raise HTTPException(status_code=400, detail="message")

# Pattern 3: Print to console
def third_function():
    print(f"ERROR: {error}")  # ❌ Not logged!
```

**Fix Required - Standardize:**
```python
# Create utils/errors.py
import logging
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.database.models.organization import Organization

logger = logging.getLogger(__name__)

class ValidationError(HTTPException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=400,
            detail=detail
        )
        logger.warning(f"Validation error: {detail}")

class NotFoundError(HTTPException):
    def __init__(self, resource: str):
        super().__init__(
            status_code=404,
            detail=f"{resource} not found"
        )

class AuthorizationError(HTTPException):
    def __init__(self, detail: str = "Not authorized"):
        super().__init__(
            status_code=403,
            detail=detail
        )

def check_org_membership(db, user_id, org_id):
    """Helper to check user belongs to org"""
    from app.database.models.membership import Membership
    
    membership = db.query(Membership).filter(
        Membership.user_id == user_id,
        Membership.organization_id == org_id,
    ).first()
    
    if not membership:
        raise AuthorizationError("User not in organization")
    
    return membership

# Usage in routes:
@router.get("/projects")
def list_projects(
    db: Session = Depends(get_session),
    ctx: CurrentContext = Depends(get_current_context),
):
    # Instead of inline checks
    check_org_membership(db, ctx.user_id, ctx.org_id)
    
    projects = db.query(Project).filter(
        Project.org_id == ctx.org_id
    ).all()
    
    return projects
```

---

### 9. HIGH: Implement Proper Logging
**Status:** 🔴 NOT IMPLEMENTED  
**Files:** All service files  
**Issue:** Only `print()` statements, no logging

**Current Code:**
```python
print("Some message")  # ❌ Lost in production!
print(f"Error: {e}")
```

**Fix Required:**
```python
# All files should have:
import logging

logger = logging.getLogger(__name__)

# Replace print with:
logger.info("Crawl started")
logger.error("Crawl failed: %s", str(e))
logger.debug("Detailed info")
logger.warning("Potential issue")

# In main.py, configure logging:
import logging
from logging.config import dictConfig

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        },
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
        "file": {
            "formatter": "default",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/signalwatch.log",
            "maxBytes": 1000000,
            "backupCount": 10,
        },
    },
    "loggers": {
        "app": {"handlers": ["default", "file"], "level": "INFO"},
    },
}

dictConfig(LOGGING_CONFIG)
```

---

## 🟡 MEDIUM PRIORITY FIXES

### 10. MEDIUM: Add Pagination to List Endpoints
**Status:** ⚠️ NOT IMPLEMENTED  
**Affected Routes:**
- `/api/signals` - could be 10000+
- `/api/projects/{id}/insights` - unbounded
- `/dashboard/overview` - hard limit 20

**Fix Required:**
```python
# Create schemas/pagination.py
from pydantic import BaseModel
from typing import TypeVar, Generic, List

T = TypeVar('T')

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int

# Update routes:
@router.get("/signals")
def list_signals(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_context),
):
    # Calculate offset
    offset = (page - 1) * page_size
    
    # Get total count
    total = db.query(Signal).filter(
        Signal.org_id == current_user.org_id
    ).count()
    
    # Get paginated results
    signals = db.query(Signal).filter(
        Signal.org_id == current_user.org_id
    ).order_by(Signal.created_at.desc()).offset(offset).limit(page_size).all()
    
    return PaginatedResponse(
        items=signals,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )
```

---

### 11. MEDIUM: Implement Rate Limiting on AI Calls
**Status:** ⚠️ NOT IMPLEMENTED  
**File:** `/app/services/process_ai_insight.py`  
**Issue:** No quota tracking for paid APIs

**Fix Required:**
```python
# Create services/quota_service.py
from datetime import datetime, timedelta
from app.core.redis_client import redis_client

class QuotaService:
    """Track API quota per organization"""
    
    @staticmethod
    def get_key(org_id: int, date: str = None):
        if not date:
            date = datetime.utcnow().strftime("%Y-%m-%d")
        return f"quota:ai_calls:{org_id}:{date}"
    
    @staticmethod
    def get_daily_limit(plan_type: str) -> int:
        """AI calls allowed per plan"""
        limits = {
            "free": 50,      # 50/day
            "pro": 500,      # 500/day
            "agency": 5000,  # 5000/day
        }
        return limits.get(plan_type, 50)
    
    @staticmethod
    def check_quota(org_id: int, org_plan: str) -> bool:
        """Check if org has quota remaining"""
        key = QuotaService.get_key(org_id)
        current = int(redis_client.get(key) or 0)
        limit = QuotaService.get_daily_limit(org_plan)
        
        if current >= limit:
            print(f"⚠️ Org {org_id} AI quota exceeded: {current}/{limit}")
            return False
        
        return True
    
    @staticmethod
    def increment(org_id: int):
        """Increment call count"""
        key = QuotaService.get_key(org_id)
        redis_client.incr(key)
        redis_client.expire(key, 86400)  # Expire in 24h

# Usage in process_ai_insight.py:
from app.services.quota_service import QuotaService

def process_ai_insight(db, diff_id, org_id):
    # Check quota
    org = db.query(Organization).filter(Organization.id == org_id).first()
    
    if not QuotaService.check_quota(org_id, org.plan_type):
        logger.warning(f"Org {org_id} quota exceeded, using fallback")
        return generate_local_ai_like_insight(...)
    
    # Call AI
    result = call_ai(...)
    
    # Increment quota
    QuotaService.increment(org_id)
    
    return result
```

---

### 12. MEDIUM: Add Competitor List Endpoint
**Status:** ❌ MISSING  
**File:** Create new route or add to`,`/api/routes/competitors.py`  
**Issue:** No way to list all competitors being tracked

**Fix Required:**
```python
# api/routes/competitors.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_session
from app.database.models.project import Project
from app.auth.dependencies import get_current_context
from app.auth.context import CurrentContext

router = APIRouter(prefix="/api/competitors", tags=["competitors"])

@router.get("")
def list_competitors(
    db: Session = Depends(get_session),
    ctx: CurrentContext = Depends(get_current_context),
):
    """
    List all competitors being tracked by this organization
    """
    projects = db.query(Project).filter(
        Project.org_id == ctx.org_id
    ).order_by(Project.created_at.desc()).all()
    
    competitors = []
    for project in projects:
        # Get latest insight for each competitor
        from app.database.models.ai_insight import AIInsight
        from app.database.models.diff import Diff
        from app.database.models.data_source import DataSource
        
        latest = db.query(AIInsight).join(
            Diff, AIInsight.diff_id == Diff.id
        ).join(
            DataSource, Diff.data_source_id == DataSource.id
        ).filter(
            DataSource.project_id == project.id
        ).order_by(AIInsight.created_at.desc()).first()
        
        competitors.append({
            "id": project.id,
            "name": project.name,
            "domain": project.domain,
            "tags": project.tags.split(",") if project.tags else [],
            "last_update": latest.created_at if latest else None,
            "last_summary": latest.summary if latest else None,
        })
    
    return competitors
```

---

## 📊 SUMMARY TABLE

| Issue | Priority | Status | Estimated Time | Files |
|-------|----------|--------|-----------------|-------|
| Report Worker | 🔴 CRITICAL | ❌ | 3hrs | NEW |
| AI Integration | 🔴 CRITICAL | ❌ | 2hrs | process_snapshot.py |
| Browser Lifecycle | 🔴 CRITICAL | ⚠️ | 3hrs | page_scraper.py |
| Session Management | 🔴 CRITICAL | ⚠️ | 4hrs | MULTIPLE |
| Data Source Status | 🟠 HIGH | ⚠️ | 2hrs | daily_crawl_runner.py |
| Robots.txt Toggle | 🟠 HIGH | ❌ | 2hrs | data_source model + scraper |
| Input Validation | 🟠 HIGH | ⚠️ | 4hrs | MULTIPLE routes |
| Error Handling | 🟠 HIGH | ⚠️ | 3hrs | MULTIPLE |
| Logging | 🟠 HIGH | ❌ | 2hrs | MULTIPLE |
| Pagination | 🟡 MEDIUM | ❌ | 3hrs | signals, insights, projects |
| Rate Limiting | 🟡 MEDIUM | ❌ | 2hrs | process_ai_insight |
| Competitor List | 🟡 MEDIUM | ❌ | 1hr | NEW route |

---

## 🎯 IMPLEMENTATION ORDER

**Week 1:**
1. ✅ Fix browser lifecycle (day 1)
2. ✅ Implement report worker (day 1-2)
3. ✅ Add AI integration (day 2)
4. ✅ Standardize session management (day 3)
5. ✅ Add data source status tracking (day 3)

**Week 2:**
6. ✅ Implement robots.txt toggle (day 1)
7. ✅ Add input validation (day 1-2)
8. ✅ Fix error handling (day 2-3)
9. ✅ Add logging (day 3)

**Week 3:**
10. ✅ Pagination (day 1)
11. ✅ Rate limiting (day 1-2)
12. ✅ Competitor list endpoint (day 2)
13. ✅ Testing & bug fixes (day 3-4)

---

## ✅ VERIFICATION CHECKLIST

After implementing fixes, verify:

- [ ] Report processing works end-to-end
- [ ] Insights appear in dashboard
- [ ] Signals triggering alerts
- [ ] Emails being sent
- [ ] No memory leaks under load test
- [ ] Status tracking works for failed crawls
- [ ] Robots.txt toggle implemented
- [ ] Input validation catches bad data
- [ ] Error messages are helpful
- [ ] Logging captures all errors
- [ ] Pagination works with large datasets
- [ ] Rate limiting prevents quota overruns
- [ ] All critical issues fixed

---

**Total Estimated Effort:** 45-60 developer hours

