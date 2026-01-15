import asyncio
import logging
from pocketoptionapi_async import AsyncPocketOptionClient, OrderDirection

class PocketHandler:
    """Handles the connection and trading with the Pocket Option API."""

    def __init__(self, ssid: str, is_demo: bool = True):
        """Initializes the PocketHandler.

        Args:
            ssid (str): The session ID for connecting to Pocket Option.
            is_demo (bool): Whether to connect to the demo or real account.
        """
        self.client = AsyncPocketOptionClient(ssid=ssid, is_demo=is_demo)
        self.logger = logging.getLogger(__name__)
        self.is_connected = False

    async def connect(self):
        """Connects to the Pocket Option API."""
        if not self.is_connected:
            self.logger.info("Connecting to Pocket Option...")
            try:
                await self.client.connect()
                self.is_connected = True
                self.logger.info("Successfully connected to Pocket Option.")
                balance = await self.client.get_balance()
                self.logger.info(f"Account balance: {balance.balance}")
            except Exception as e:
                self.logger.error(f"Failed to connect to Pocket Option: {e}", exc_info=True)
                self.is_connected = False
        else:
            self.logger.info("Already connected to Pocket Option.")

    async def disconnect(self):
        """Disconnects from the Pocket Option API."""
        if self.is_connected:
            self.logger.info("Disconnecting from Pocket Option...")
            await self.client.disconnect()
            self.is_connected = False
            self.logger.info("Successfully disconnected from Pocket Option.")

    async def place_trade(self, asset: str, amount: int, direction: str, duration: int):
        """Places a trade on Pocket Option.

        Args:
            asset (str): The asset to trade (e.g., 'EURUSD_otc').
            amount (int): The amount to invest.
            direction (str): The trade direction ('call' or 'put').
            duration (int): The trade duration in seconds.
        """
        if not self.is_connected:
            self.logger.error("Cannot place trade: not connected to Pocket Option.")
            return

        try:
            order_direction = OrderDirection.CALL if direction.lower() == 'call' else OrderDirection.PUT

            self.logger.info(f"Placing a {direction.upper()} trade for {asset} with amount {amount} and duration {duration}s.")

            order = await self.client.place_order(
                asset=asset,
                amount=amount,
                direction=order_direction,
                duration=duration
            )

            if order:
                self.logger.info(f"Successfully placed trade. Order ID: {order.order_id}")
                # In a real scenario, you might want to track this order
            else:
                self.logger.warning("Trade placement did not return an order object.")

        except Exception as e:
            self.logger.error(f"An error occurred while placing the trade: {e}", exc_info=True)
