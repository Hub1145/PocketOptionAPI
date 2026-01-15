import asyncio
import logging
import re
from datetime import datetime, timedelta
from telethon import TelegramClient, events
from pocket_handler import PocketHandler
from config import Config

class TelegramHandler:
    """Handles Telegram connection, message parsing, and trade scheduling."""

    def __init__(self, config: Config, pocket_handler: PocketHandler):
        """Initializes the TelegramHandler.

        Args:
            config (Config): The application configuration object.
            pocket_handler (PocketHandler): The handler for Pocket Option trading.
        """
        self.config = config
        self.pocket_handler = pocket_handler
        self.client = TelegramClient(
            'bot_session',
            self.config.telegram_api_id,
            self.config.telegram_api_hash
        )
        self.logger = logging.getLogger(__name__)

    async def start(self):
        """Starts the Telegram client and adds a message handler."""
        self.logger.info("Starting Telegram client...")
        # The client will prompt for phone, password, and 2FA code on first run
        await self.client.start()
        self.logger.info("Telegram client started.")

        # Add event handler for new messages in the specified channel
        @self.client.on(events.NewMessage(chats=self.config.telegram_channel_id))
        async def _message_handler(event):
            await self._handle_message(event.message)

        self.logger.info(f"Listening for messages in channel: {self.config.telegram_channel_id}")
        # Keep the client running
        await self.client.run_until_disconnected()

    async def _handle_message(self, message):
        """Handles a new message, parsing and scheduling a trade if it's a signal."""
        self.logger.debug(f"Received message: {message.text}")
        signal = self._parse_signal(message.text)
        if signal:
            # Schedule the trade to run in the background without blocking the message handler
            asyncio.create_task(self._schedule_trade(signal))

    def _parse_signal(self, message_text: str):
        """
        Parses a trade signal from a multi-line message text, ignoring emojis.
        Expected format:
            POCKET OPTION [M1]

            🔥 GBPAUD-OTC
            👑 M1
            🫡 15:23:07
            ❤️ call
        """
        try:
            asset, duration, target_minute, direction = None, None, None, None

            for line in message_text.strip().split('\n'):
                # Clean the line by removing leading non-word characters (like emojis) and whitespace
                clean_line = re.sub(r'^\W+', '', line).strip()

                if not clean_line:
                    continue

                # Match asset (e.g., GBPAUD-OTC or EURUSD)
                if re.match(r'^[A-Z/]+(-OTC)?$', clean_line):
                    asset = clean_line
                # Match duration (e.g., M1, M5)
                elif re.match(r'^M\d+$', clean_line, re.IGNORECASE):
                    duration = int(clean_line[1:]) * 60
                # Match time (e.g., 15:23:07)
                elif re.match(r'^\d{1,2}:\d{2}:\d{2}$', clean_line):
                    # Extract the minute part of the time
                    target_minute = int(clean_line.split(':')[1])
                # Match direction
                elif clean_line.lower() in ['call', 'put']:
                    direction = clean_line.lower()

            if all([asset, duration, target_minute is not None, direction]):
                signal = {
                    'asset': asset,
                    'duration': duration,
                    'minute': target_minute,
                    'direction': direction
                }
                self.logger.info(f"Parsed signal: {signal}")
                return signal
            else:
                 self.logger.warning(f"Could not parse a valid signal from message:\n{message_text}")
                 self.logger.debug(f"Parsed values: asset={asset}, duration={duration}, minute={target_minute}, direction={direction}")
                 return None

        except Exception as e:
            self.logger.error(f"Error parsing signal: {e}\nMessage was:\n{message_text}", exc_info=True)
            return None

    async def _schedule_trade(self, signal: dict):
        """Schedules a trade to be executed at the precise start of the target minute."""
        try:
            # Note: This implementation is timezone-naive and relies on the server's local time,
            # which aligns with the user's request to trigger based on the current minute.
            # For more complex scenarios, implementing timezone awareness would be a robust enhancement.
            now = datetime.now()
            target_minute = signal['minute']

            # Calculate the next occurrence of the target minute
            target_dt = now.replace(minute=target_minute, second=0, microsecond=0)

            # If the target time in the current hour has already passed, schedule it for the next hour
            if target_dt <= now:
                target_dt += timedelta(hours=1)
                # This ensures that if the current time is 15:24 and signal is for 23, it schedules for 16:23, not 15:23.
                target_dt = target_dt.replace(minute=target_minute)

            wait_seconds = (target_dt - now).total_seconds()

            if wait_seconds > 0 and wait_seconds < 3600: # Sanity check to avoid waiting for too long
                self.logger.info(f"Waiting for {wait_seconds:.2f} seconds to place trade for {signal['asset']} at minute {target_minute:02d}.")
                await asyncio.sleep(wait_seconds)

                self.logger.info(f"Executing scheduled trade for {signal['asset']}.")
                await self.pocket_handler.place_trade(
                    asset=signal['asset'],
                    amount=self.config.trade_amount,
                    direction=signal['direction'],
                    duration=signal['duration']
                )
            else:
                self.logger.warning(f"Trade for {signal['asset']} at minute {target_minute} was not scheduled. Calculated wait time was {wait_seconds:.2f}s.")

        except Exception as e:
            self.logger.error(f"Error scheduling or executing trade: {e}", exc_info=True)
