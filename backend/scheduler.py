import threading
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor
from backend.config import load_settings
from backend.agent import run_agent_pipeline

# IST timezone — all scheduled times are in India Standard Time
IST_TIMEZONE = "Asia/Kolkata"

# Global scheduler instance with IST timezone
scheduler = BackgroundScheduler(timezone=IST_TIMEZONE, executors={'default': ThreadPoolExecutor(1)})

def daily_job(niche: str):
    """Triggered daily by the scheduler."""
    print(f"[SCHEDULER] Triggering automated run for niche '{niche}'...")
    # Run in a background thread to prevent blocking
    thread = threading.Thread(target=run_agent_pipeline, args=(niche,))
    thread.daemon = True
    thread.start()

def configure_scheduler():
    """Sets up or updates the daily scheduler based on user settings."""
    settings = load_settings()
    is_active = settings.get("scheduler_active", False)
    
    # Remove existing jobs if any
    scheduler.remove_all_jobs()
    
    if is_active:
        # Load times
        times = [
            settings.get("daily_time_1", "09:00"),
            settings.get("daily_time_2", "14:00"),
            settings.get("daily_time_3", "19:00")
        ]
        
        # Load niches to rotate
        niches = settings.get("selected_niches", ["fun_facts", "sports", "trending"])
        if not niches:
            niches = ["fun_facts"]
            
        for i, run_time in enumerate(times):
            if not run_time:
                continue
            try:
                hour, minute = map(int, run_time.split(":"))
                # Rotate niches based on job index
                niche = niches[i % len(niches)]
                
                scheduler.add_job(
                    daily_job,
                    "cron",
                    hour=hour,
                    minute=minute,
                    args=[niche],
                    id=f"daily_run_{i+1}",
                    timezone=IST_TIMEZONE,
                    misfire_grace_time=600,   # allow up to 10min late (e.g. if laptop just woke)
                    coalesce=True             # if missed multiple, only run once
                )
                print(f"[SCHEDULER] Daily job #{i+1} set for {run_time} IST (Niche: {niche}).")
            except Exception as e:
                print(f"[SCHEDULER] Error configuring job #{i+1} at {run_time}: {e}")
                
def start_scheduler():
    """Starts the scheduler in the background."""
    if not scheduler.running:
        scheduler.start()
        print("[SCHEDULER] Background scheduler started.")
    configure_scheduler()

def stop_scheduler():
    """Stops the scheduler."""
    if scheduler.running:
        scheduler.shutdown()
        print("[SCHEDULER] Background scheduler stopped.")

