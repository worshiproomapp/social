"""Word budget and read-time model: essential words at 180 wpm (3 words/s), plus 1.5 s to orient and a 1.0 s pause at the
end. A video fits when the modeled read is no longer than its length. Labels, dates and references are not counted."""
import re
from . import sources as S
WPS, ORIENT, PAUSE = 3.0, 1.5, 1.0
SKIP = {'label', 'date', 'next_label', 'ref'}


def words(spec):
    out = []
    for path in S.TEXT_FIELDS[spec['template']]:
        if path in SKIP: continue
        for _, v in S.resolve(spec, path): out += S.strings(v)
    return sum(len(re.findall(r"[\w’'–-]+", x)) for x in out)


def needed(spec):
    return ORIENT + words(spec) / WPS + PAUSE


def fits(spec):
    return spec.get('place') == 'pin' or needed(spec) <= spec.get('seconds', 11)
