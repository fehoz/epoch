# epoch
Paste a Unix timestamp or an ISO 8601 date into epoch and it shows the other forms, next to a live clock.

If you read logs, API responses or database rows, you have probably stared at `1700000000` and wondered what day it was. Paste it in, and epoch answers straight away.

## Questions, mostly answered

**What can I paste into the box?**
Three kinds of input work: whole or fractional seconds (`1700000000`, `1700000000.25`), milliseconds (`1700000000000`), and ISO 8601 dates (`2026-12-17T09:30:00Z`, `2026-12-17 09:30:00+02:00`, `2026-12-17`). Conversion happens as you type, and Enter also saves it to history.

**How does it tell seconds from milliseconds?**
By size. Any number with an absolute value of 100 billion or more is read as milliseconds, because as seconds it would be the year 5138. That rule fails for dates before March 1973 given in milliseconds, so use seconds for those.

**What about dates with no timezone?**
They are read as your computer's local time. Add a `Z` or an offset like `+05:30` if you meant something else.

**What do the six result rows show?**
Seconds, milliseconds, the ISO form in UTC, your local time with its zone name, the same moment at an offset you choose, and a relative phrase such as "3 days ago" or "in 2 hours". Each has a Copy button.

**How do I see another timezone?**
Type an offset in the small Offset box: `+05:30`, `-8`, `+0900` and `UTC` are all fine, up to 14 hours either way. These are fixed offsets, so daylight saving rules for a named region are not applied. That is a deliberate choice, since it keeps the app independent of any timezone database.

**Where is the live clock getting its time?**
From your system clock, once per second, shown as a Unix number and as a UTC date. The Now button copies the current second into the input box.

**Is anything stored?**
Yes, the last 50 inputs you confirmed. They sit in `history.json` in `~/.config/epoch/`, or in `%APPDATA%\epoch` on Windows. Double-click one in the list to load it again. Delete the file to clear the history.

## Install and run

Python 3.8 or newer with Tk is required. On Debian and Ubuntu, `sudo apt install python3-tk` provides it. Elsewhere it is part of the standard installer.

```
python3 app.py
```

You can skip the checkout: download `epoch.pyz` from the Releases page and run it.

```
python3 epoch.pyz
```

## Keys

| Shortcut | What happens |
| --- | --- |
| Enter (in the input) | Convert and save to history |
| Ctrl+N | Fill in the current time and convert |
| Ctrl+L | Put the cursor in the input box |

## Worked examples

- Input `0` gives 1970-01-01T00:00:00Z, the start of Unix time.
- Input `2038-01-19T03:14:07Z` gives 2147483647, the largest value a signed 32-bit counter can hold.
- Input `1700000000` with offset `+09:00` shows 2023-11-15T07:13:20+09:00, which is already the next calendar day in Tokyo.

## What the offset box accepts

A sign is optional and defaults to plus. Hours may be one or two digits, and minutes are optional with or without a colon, so `5`, `+05`, `+0530` and `+05:30` are all valid. The words `UTC` and `GMT` are accepted too, alone or in front of a number, so `UTC+2` works. Anything outside minus 14 hours to plus 14 hours is rejected with a message under the input box, which avoids silently showing a time for a zone that does not exist.

## Reading the relative column

The phrase is worked out against the clock at the moment you convert, not continuously, so "just now" will not turn into "a minute ago" while the window sits there. Press Enter again to refresh it. Anything under five seconds away reads "just now", anything under a minute is shown in seconds, and after that the unit steps up through minutes, hours, days, months and years.

## Tips for log files

Server logs often mix seconds and milliseconds in one file. Because epoch guesses from the magnitude, you can paste values from either style without changing a setting. If a result lands in 1970 you probably pasted seconds that were really microseconds, so divide by a thousand and try again. Nanosecond values from some tracing tools need dividing by a million.

For database exports, paste the ISO string straight in, including the fractional part, and read the Unix seconds row to get a number you can compare in a spreadsheet.

## Known gaps

Relative time is approximate. A month is 30 days and a year is 365, and only the largest unit is shown, so 400 days reads as "1 year ago". Leap seconds are not represented, because Unix time ignores them as well. Years before 1 or after 9999 raise an out-of-range message. The local time label uses whatever abbreviation your operating system gives the zone, which on some systems is a long name rather than something like CET.

Python 3.8's date parser is stricter than newer versions. It handles the common ISO forms above, but things like week dates (`2026-W51-4`) are rejected on older interpreters.

## Planned

- Named timezones through the standard `zoneinfo` module where available.
- A side-by-side difference calculator between two moments.
- Batch conversion of a pasted column of numbers.
- Choosing a custom date format.

## License

MIT.
