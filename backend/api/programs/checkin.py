"""P19-A8-T3: rotating QR check-in token.

The token is "<window>.<mac>". The window is the unix time divided by STEP
seconds, and the mac is an HMAC (keyed by SECRET_KEY) over the session id and
the window. A token is good for its own window and the one before, so it lives
at most 2 * STEP seconds and a token for one session never opens another.

shortcut: the token proves "someone saw the screen in the last minute", not
who. A learner could pass a photo of the code to a friend inside that minute.
Upgrade: bind a per-learner nonce shown in the app, or add location checks.
"""
import hmac
import time

from django.utils.crypto import salted_hmac

STEP = 30  # seconds per window
ACCEPT_WINDOWS = 2  # current and previous


def _now():
    return time.time()


def _window(at=None):
    return int((_now() if at is None else at) // STEP)


def _mac(session_id, window):
    return salted_hmac("programs.session.checkin", f"{int(session_id)}:{int(window)}").hexdigest()[:32]


def make_token(session_id, at=None):
    w = _window(at)
    return f"{w}.{_mac(session_id, w)}"


def seconds_left(at=None):
    """Seconds until the current token stops being the newest one."""
    now = _now() if at is None else at
    return int(STEP - (now % STEP))


def check_token(session_id, token):
    """True when the token is well formed, signed for this session, and not older than the grace."""
    if not isinstance(token, str) or len(token) > 64 or token.count(".") != 1:
        return False
    w_text, mac = token.split(".")
    if not w_text.isdigit() or len(w_text) > 12:
        return False
    w = int(w_text)
    current = _window()
    if w > current or current - w >= ACCEPT_WINDOWS:
        return False
    return hmac.compare_digest(mac, _mac(session_id, w))
