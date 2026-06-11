"""Run main.py with detailed error logging"""
import sys
import traceback
import logging

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('error_log.txt', mode='w'),
        logging.StreamHandler(sys.stdout)
    ]
)

try:
    logging.info("=" * 50)
    logging.info("Starting application...")
    logging.info("=" * 50)

    logging.info("Importing main module...")
    from main import App
    logging.info("SUCCESS: main module imported")

    logging.info("Creating App instance...")
    app = App()
    logging.info("SUCCESS: App created")

    logging.info("Starting mainloop...")
    app.mainloop()

except Exception as e:
    logging.error("=" * 50)
    logging.error(f"FATAL ERROR: {type(e).__name__}")
    logging.error(f"Message: {str(e)}")
    logging.error("=" * 50)
    logging.error("Full Traceback:")
    logging.error(traceback.format_exc())
    logging.error("=" * 50)

    print("\n\nERROR HAS BEEN LOGGED TO: error_log.txt")
    print("Please check the error_log.txt file for details")

    sys.exit(1)
