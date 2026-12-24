# -*- coding: utf-8 -*-
"""Bubble-mode classifier and line measurer shared by audit.py and fix.py.

THE RULE (evidence in BUBBLE_AUDIT.md):
  <E637 a b>  opens the bottom-screen partner speech bubble (a = protagonist
              layout, b = partner slot).  <E639 a b> swaps the partner and stays
              in bubble mode.  <E638> closes it.  Text drawn while the bubble is
              open is bubble text; everything else is the top dialogue box or
              another widget.
  The state is engine-level and outlives an entry: the _MES_n / _END / macro
  entries are verbatim excerpts (MCRS..MCRE macro sections) of a parent entry, so
  an entry that closes with <E638> without opening was entered in bubble mode,
  and an entry with neither code is resolved by finding the same page text in an
  entry whose state is known.
"""
import re

TAG = re.compile(r'<[^>]*>')
RUBY = re.compile(r'<RUBY>\s*<RB>(.*?)</RB>\s*<RT>.*?</RT>\s*</RUBY>', re.S)
OPEN = re.compile(r'<E637(?:\s[^>]*)?>')
CLOSE = re.compile(r'<E638(?:\s[^>]*)?>')
ANY = re.compile(r'<[^>]*>|[^<]+')
PAGE = '<PAGE>'


def vis(s):
    return TAG.sub('', RUBY.sub(lambda m: m.group(1), s))


def px(line, adv):
    return sum(adv.get(ord(c), 0) for c in vis(line))


def page_key(page):
    """Identity of a page's drawn text, for matching excerpt copies."""
    return ' '.join(vis(page).split())


def classify_entry(text):
    """Return list of dicts per page: idx, text, mode ('bubble'|'top'|None),
    how ('span'|'inherit'|'outside'|None), e637 (args of the governing open)."""
    pages = text.split(PAGE)
    # initial state: bubble if the first E637/E638 seen in the entry is a close
    first_open = OPEN.search(text)
    first_close = CLOSE.search(text)
    if first_close and (not first_open or first_close.start() < first_open.start()):
        state, how, args = True, 'inherit', '?'
    elif first_open:
        state, how, args = False, 'outside', None
    else:
        state, how, args = None, None, None
    out = []
    for i, p in enumerate(pages):
        mode = None
        mode_how = None
        mode_args = None
        seen_text = False
        for m in ANY.finditer(p):
            tok = m.group(0)
            if tok.startswith('<'):
                if OPEN.match(tok):
                    state, how, args = True, 'span', tok[5:-1].strip()
                elif CLOSE.match(tok):
                    state, how, args = False, 'outside', None
            elif tok.strip() and not seen_text:
                seen_text = True
                mode = state
                mode_how = how
                mode_args = args
        out.append(dict(idx=i, text=p, has_text=seen_text,
                        mode=(None if mode is None else ('bubble' if mode else 'top')),
                        how=mode_how, e637=mode_args))
    return out


def page_lines(page):
    """Visible lines of a page (tags kept), split on CRLF/LF, empties dropped."""
    raw = page.replace('\r\n', '\n').split('\n')
    return [l for l in raw if vis(l).strip()]
