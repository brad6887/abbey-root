"""Local civil-time plan. All solar offsets are in minutes."""
from calendar import isleap
from datetime import timedelta
from math import acos, cos, degrees, pi, radians, sin
import re
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('America/Chicago')


def minute(value):
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', value):
        raise ValueError('Invalid local time')
    return int(value[:2])*60 + int(value[3:])


def validate(c):
    wake, rise, dusk, evening, sleep = (
        minute(c[k]) for k in ('wake', 'fallback_rise', 'fallback_set', 'evening', 'sleep'))
    if not wake < rise < dusk < evening < sleep:
        raise ValueError('Invalid anchor order')
    if any(type(c[k]) is not int or not 1 <= c[k] <= 180
           for k in ('rise_minutes', 'before_set', 'after_set')):
        raise ValueError('Invalid offset')
    levels = c['levels']
    if len(levels) != 7 or any(type(n) is not int or not 0 <= n <= 100
                               or not c['minimum'] <= n <= c['maximum']
                               for n in levels+[c['emergency'], c['minimum'], c['maximum']]):
        raise ValueError('Invalid brightness')
    if c['minimum'] < 1 or not isinstance(c['additional_warnings'], list) or any(
            not re.fullmatch('[A-Za-z -]+ Warning', w) for w in c['additional_warnings']):
        raise ValueError('Invalid policy')


def solar(now, lat, lon):
    # NOAA fractional year, equation of time and standard apparent horizon.
    noon = now.replace(hour=12, minute=0)
    a = 2*pi*(noon.timetuple().tm_yday-1)/(365+isleap(noon.year))
    eq = 229.18*(.000075+.001868*cos(a)-.032077*sin(a)-.014615*cos(2*a)-.040849*sin(2*a))
    dec = (.006918-.399912*cos(a)+.070257*sin(a)-.006758*cos(2*a)
           +.000907*sin(2*a)-.002697*cos(3*a)+.00148*sin(3*a))
    x = radians(lat)
    span = 4*degrees(acos((cos(radians(90.833))-sin(x)*sin(dec))/(cos(x)*cos(dec))))
    mid = 720-4*lon-eq+noon.utcoffset().total_seconds()/60
    return round(mid-span), round(mid+span)


def plan(now, c, coords):
    wake, evening, sleep = (minute(c[k]) for k in ('wake', 'evening', 'sleep'))
    try:
        rise, dusk = solar(now, *coords)
        if not 0 < rise < dusk < 1440:
            raise ValueError()
        source = 'solar'
    except (TypeError, ValueError, ArithmeticError):
        rise, dusk = minute(c['fallback_rise']), minute(c['fallback_set'])
        source = 'fallback'
    a, b, day, pre, sunset, late, night = c['levels']
    points = [(wake, a)]
    for t, level in [(rise, b), (rise+c['rise_minutes'], day),
                     (dusk-c['before_set'], pre), (dusk, sunset),
                     (dusk+c['after_set'], late)]:
        if points[-1][0] < t < evening:
            if t == dusk-c['before_set'] and t > rise+c['rise_minutes']:
                # Hold daytime until one ramp interval before the pre-sunset anchor.
                hold = t-c['before_set']
                if hold > points[-1][0]:
                    points.append((hold, day))
            points.append((t, level))
    points.extend([(evening, night), (sleep, None)])
    m = now.hour*60+now.minute
    target = None
    next_day = m >= sleep
    next_minute = wake
    for (start, low), (end, high) in zip(points, points[1:]):
        if start <= m < end:
            target = low if high is None else round(low+(high-low)*(m-start)/(end-start))
            next_minute = end
            break
    transition = now.date()+timedelta(days=int(next_day))
    return dict(scheduled=target, source=source,
                next=f'{transition} {next_minute//60:02}:{next_minute%60:02}')
