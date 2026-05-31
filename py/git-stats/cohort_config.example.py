#!/usr/bin/env python3
"""
Template study config. Copy to cohort_config.py (which is gitignored) and fill in your
real roster — cohort_config.py holds employee names/emails and must NOT be committed.

Each person is matched against git commits by email OR normalized author name, so list
every alias they commit under: work + personal emails, name spellings, laptop-hostname
emails, bot/agent identities (e.g. a `*-claude` Claude Code identity), and typo'd domains.
"""
import datetime as dt

# Analysis window + reference dates
WINDOW_START = dt.date(2025, 7, 1)                          # start of the weekly series
BASELINE = (dt.date(2025, 10, 1), dt.date(2025, 12, 31))   # an expected-flat baseline window
CUTOFF = dt.date(2025, 10, 1)                              # "were they around by then?" reference

PEOPLE = [
    dict(name="Engineer One",
         emails={"eng1@example.com", "eng1.personal@gmail.com"},
         names={"engineer one", "eng1", "e. one"}),
    dict(name="Engineer Two",
         emails={"eng2@example.com", "eng2-claude@example.com"},   # incl. AI-agent identity
         names={"engineer two", "eng2"}),
    # ... add the rest of the cohort ...
]

# Optional Out-Of-Office calendar name-match overrides: name -> (positive, negative) words.
# Use to disambiguate shared first names or capture nicknames. Empty dict is fine.
NAME_KEY_OVERRIDES = {
    # "Engineer One": (["eng1", "e1"], ["someone-else-with-same-first-name"]),
}
