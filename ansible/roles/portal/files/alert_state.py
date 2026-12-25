"""Validate the complete point collection and reduce active public CAP events."""
from datetime import datetime


def stamp(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError()
    return dt.timestamp()


class InvalidFeed(ValueError):
    """Fixed, non-payload diagnostic labels only."""


def reduce_alerts(feed, now, previous, metrics=None):
    if (not isinstance(feed, dict) or feed.get('type') != 'FeatureCollection'
            or not isinstance(feed.get('features'), list)
            or not isinstance(feed.get('pagination', {}), dict)
            or feed.get('pagination', {}).get('next')):
        raise InvalidFeed('collection-structure')
    try:
        updated = stamp(feed['updated'])
    except (KeyError, TypeError, AttributeError, ValueError, OverflowError, OSError):
        raise InvalidFeed('collection-timestamp') from None
    # NWS ActiveAlertCollection.updated is the last change, not HTTP age.
    if metrics is not None:
        metrics['change_lag_s'] = int(now-updated)
    if updated > now:
        raise InvalidFeed('collection-future')
    if updated < previous:
        raise InvalidFeed('collection-regression')
    messages = {}
    for feature in feed['features']:
        if (not isinstance(feature, dict) or feature.get('type') != 'Feature'
                or not isinstance(feature.get('properties'), dict)):
            raise InvalidFeed('collection-structure')
        p = feature['properties']
        status, scope, kind = p.get('status'), p.get('scope'), p.get('messageType')
        # Match the dashboard. Validate all three before excluding a message
        # and never put excluded identifiers or references in the CAP graph.
        if (status not in ('Actual', 'Test', 'Exercise', 'System', 'Draft')
                or scope not in ('Public', 'Private', 'Restricted')
                or kind not in ('Alert', 'Update', 'Cancel', 'Ack', 'Error')):
            raise InvalidFeed('cap-classification')
        if status != 'Actual' or scope != 'Public' or kind in ('Ack', 'Error'):
            continue
        key = p['id']
        sent = stamp(p['sent'])
        refs = p['references']
        if (not isinstance(key, str) or not key.strip() or sent > now
                or not isinstance(refs, list) or (kind != 'Alert' and not refs)):
            raise ValueError()
        ids = [ref['identifier'] for ref in refs]
        if any(not isinstance(x, str) or not x.strip() for x in ids):
            raise ValueError()
        alert = None
        if kind != 'Cancel':
            if any(not isinstance(p[k], str) or not p[k].strip()
                   for k in ('event', 'areaDesc', 'description', 'senderName')):
                raise ValueError()
            if (p['severity'] not in ('Extreme','Severe','Moderate','Minor','Unknown')
                    or p['urgency'] not in ('Immediate','Expected','Future','Past','Unknown')
                    or p['certainty'] not in ('Observed','Likely','Possible','Unlikely','Unknown')):
                raise ValueError()
            start, expiry = stamp(p['effective']), stamp(p['expires'])
            if expiry <= start:
                raise ValueError()
            if p.get('ends') is not None:
                expiry = min(expiry, stamp(p['ends']))
            if start <= now < expiry:
                alert = p['event'], expiry
        item = (sent, ids if kind != 'Alert' else [], alert)
        if key in messages and messages[key] != item:
            raise ValueError()
        messages[key] = item
    removed = {ref for key, (sent, refs, _) in messages.items() for ref in refs
               if ref != key and ref in messages and messages[ref][0] <= sent}
    deadlines = {}
    for key, (_, _, alert) in messages.items():
        if alert and key not in removed:
            event, end = alert
            deadlines[event] = max(end, deadlines.get(event, 0))
    return updated, deadlines
