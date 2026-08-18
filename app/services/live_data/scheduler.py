"""
app/services/live_data/scheduler.py

Optional in-process background scheduler for automatic live-data syncing.
Disabled by default — enable with ENABLE_SCHEDULER=1 in .env once real
providers are configured in the live_data/*_service.py modules (otherwise
this would just run no-op syncs on a timer).

Requires the optional `APScheduler` package (see requirements.txt).

IMPORTANT CAVEATS before enabling in production:
  - In-process schedulers don't play well with multi-worker deployments
    (gunicorn with >1 worker would run the job once per worker). Prefer an
    external scheduler (OS cron, a hosting platform's scheduled-job
    feature, or GitHub Actions cron) calling `flask sync-live-data`
    instead — see the CLI command registered in app/__init__.py.
  - This module is provided for local/single-worker convenience only.
"""

import os


def init_scheduler(app):
    """Call from create_app() — this is a no-op unless ENABLE_SCHEDULER=1."""
    if os.environ.get("ENABLE_SCHEDULER") != "1":
        return None

    # Avoid double-scheduling when Flask's debug reloader spawns a child process
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return None

    try:
        from apscheduler.schedulers.background import BackgroundScheduler
    except ImportError:
        app.logger.warning(
            "ENABLE_SCHEDULER=1 but APScheduler isn't installed. "
            "Run `pip install APScheduler` or use an external cron calling "
            "`flask sync-live-data` / `flask check-notifications` instead."
        )
        return None

    from app.services.live_data.sync_service import run_full_sync
    from app.services.notification_service import check_and_notify_watchlist_events

    scheduler = BackgroundScheduler(daemon=True)

    @scheduler.scheduled_job("interval", minutes=int(os.environ.get("SYNC_INTERVAL_MINUTES", 30)))
    def _scheduled_sync():
        with app.app_context():
            run_full_sync()

    @scheduler.scheduled_job("cron", hour=8, minute=0)
    def _scheduled_notifications():
        with app.app_context():
            check_and_notify_watchlist_events()

    scheduler.start()
    app.logger.info("Background scheduler started (live data sync + daily notification check).")
    return scheduler
