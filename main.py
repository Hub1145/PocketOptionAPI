import asyncio
import logging
from config import Config
from pocket_handler import PocketHandler
from telegram_handler import TelegramHandler

# --- Basic Logging Setup ---
# This setup logs to the console. For production, you might want to log to a file.
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
# Suppress noisy logs from the websocket library, showing only warnings and errors
logging.getLogger('websockets').setLevel(logging.WARNING)
# --- End Logging Setup ---

async def main():
    """
    Main function to initialize and run the trading bot.
    """
    logger = logging.getLogger(__name__)
    logger.info("Starting the trading bot...")

    try:
        # 1. Load configuration
        config = Config()
        logger.info("Configuration loaded.")

        # --- Validate Configuration ---
        # A simple check to ensure essential configs are present.
        if not all([config.telegram_api_id, config.telegram_api_hash, config.telegram_channel_id, config.pocket_option_ssid]):
            logger.error("One or more required configuration values are missing in config.json. Please fill them out.")
            return
        # --- End Validation ---

        # 2. Initialize handlers
        pocket_handler = PocketHandler(
            ssid=config.pocket_option_ssid,
            is_demo=config.pocket_option_is_demo
        )
        telegram_handler = TelegramHandler(config=config, pocket_handler=pocket_handler)
        logger.info("Handlers initialized.")

    except Exception as e:
        logger.error(f"Failed to initialize the bot: {e}", exc_info=True)
        return

    try:
        # 3. Connect to Pocket Option
        await pocket_handler.connect()

        # If connection fails, pocket_handler will log the error and we should stop.
        if not pocket_handler.is_connected:
            logger.error("Could not connect to Pocket Option. Shutting down.")
            return

        # 4. Start the Telegram handler to listen for signals
        # This will run indefinitely until the script is stopped.
        await telegram_handler.start()

    except (KeyboardInterrupt, SystemExit):
        logger.info("Shutdown signal received.")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}", exc_info=True)
    finally:
        # 5. Graceful shutdown
        logger.info("Shutting down bot...")
        if pocket_handler and pocket_handler.is_connected:
            await pocket_handler.disconnect()
        logger.info("Bot has been shut down.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # This is to gracefully handle a Ctrl+C in the event loop itself
        logging.getLogger(__name__).info("Bot stopped by user.")
