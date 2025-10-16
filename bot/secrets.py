from __future__ import annotations

from typing import Optional, Tuple
import keyring

SERVICE = "POOL_TRADING_BOT"


def save_api_credentials(exchange_id: str, api_key: str, api_secret: str, api_password: Optional[str] = None) -> None:
    ns = f"{SERVICE}:{exchange_id}"
    keyring.set_password(ns, "API_KEY", api_key)
    keyring.set_password(ns, "API_SECRET", api_secret)
    if api_password is not None:
        keyring.set_password(ns, "API_PASSWORD", api_password)


def load_api_credentials(exchange_id: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    ns = f"{SERVICE}:{exchange_id}"
    api_key = keyring.get_password(ns, "API_KEY")
    api_secret = keyring.get_password(ns, "API_SECRET")
    api_password = keyring.get_password(ns, "API_PASSWORD")
    return api_key, api_secret, api_password
