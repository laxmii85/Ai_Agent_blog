# scheduler.py
import schedule
import time
import logging
from main import run

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("FinanceNewsAgent.Scheduler")

if __name__ == "__main__":
    logger.info("Starting Finance News Agent Scheduler...")
    logger.info("Executing initial ingestion run...")
    try:
        run()
    except Exception as e:
        logger.error(f"Error during initial execution: {e}")
        
    logger.info("Scheduling pipeline execution to run every 4 hours.")
    schedule.every(4).hours.do(run)
    
    logger.info("Scheduler loop is active.")
    try:
        while True:
            schedule.run_pending()
            time.sleep(10)
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped by user request.")
