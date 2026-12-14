"""Which install button the landing leads with, from the User-Agent.

The app installs as a PWA everywhere it can (Chrome/Edge on Android and on
a computer); iPhone has no install prompt yet, so it gets the waitlist.
The guess only picks which variant shows first: all three are rendered and
public.js corrects the one case a UA hides (iPadOS posing as a Mac).
"""

import re

ANDROID = "android"
IOS = "ios"
DESKTOP = "desktop"

_IOS = re.compile(r"iPhone|iPad|iPod", re.I)
_ANDROID = re.compile(r"Android", re.I)


def detect(user_agent: str | None) -> str:
    ua = user_agent or ""
    if _IOS.search(ua):
        return IOS
    if _ANDROID.search(ua):
        return ANDROID
    return DESKTOP
