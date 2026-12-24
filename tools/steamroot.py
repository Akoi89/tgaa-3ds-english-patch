"""TGAAC_STEAM, either form.

Point TGAAC_STEAM at the Chronicles install folder (the one that holds
nativeDX11x64) or at nativeDX11x64 itself. Every script that reads this
variable goes through native(), so both work. A few scripts in dlc_ai_voice,
jpvoice and banner_tools ignore it and use a fixed "TGAAC Steam" folder.
"""
import os


def native():
    s = os.environ.get('TGAAC_STEAM', '')
    if not s:
        return ''
    t = s.rstrip('/\\')
    if os.path.basename(t).lower() == 'nativedx11x64':
        return s
    return os.path.join(s, 'nativeDX11x64')
