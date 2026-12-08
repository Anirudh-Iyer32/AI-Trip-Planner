"""Deterministic, explicitly synthetic Voyage classroom analytics scenario.

Dry run by default. --send-ga uses local GA4 Measurement Protocol credentials.
--send-posthog uses the public PostHog project token from the deployed app.
Synthetic events use a separate experiment ID and never represent real visitors.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import time
import urllib.parse
import urllib.request

DEMO_ID = 'voyage_ab_exam_demo_v1'
DATASET = 'voyage_exam_demo_v1'
BASE = datetime(2026, 12, 3, 9, tzinfo=timezone.utc)
HISTORY_START = datetime(2026, 11, 1, 9, tzinfo=timezone.utc)


def make_events():
    events = []
    cohorts = {'A': list(range(180)), 'B': list(range(180, 400))}
    for variant, people in cohorts.items():
        for local_index, user_index in enumerate(people):
            # Three acquisition days let PostHog show Day 1 and Day 2 retention.
            acquired = BASE + timedelta(days=local_index % 3, minutes=(local_index * 11) % 600)
            uid = f'voyage-demo-{user_index:04d}'
            common = {'app':'voyage','schema_version':1,'experiment_id':DEMO_ID,
                      'experiment_variant':variant,'assignment_type':'synthetic_test',
                      'demo_dataset':DATASET,'test_data':True,'page_name':'version_b' if variant == 'B' else 'planner'}
            def add(name, seconds, **extra):
                events.append({'event':name,'distinct_id':uid,'timestamp':(acquired+timedelta(seconds=seconds)).isoformat(),
                               'properties':{**common,**extra,'$session_id':f'demo-session-{user_index:04d}'}})
            add('page_view', 0)
            add('experiment_exposure', 2)
            if variant == 'A':
                if local_index < 108: add('plan_started', 45)
                if local_index < 70: add('plan_generated', 185, duration_seconds=140)
                if local_index < 30: add('plan_downloaded', 205)
                if local_index < 14: add('plan_feedback_submitted', 220, rating=4)
                add('session_summary', 200, session_duration_seconds=200, meaningful_clicks=2+(local_index%4))
            else:
                if local_index < 154: add('destination_viewed', 20, destination='coorg')
                if local_index < 93: add('destination_filter_used', 28, filter='nature')
                if local_index < 56: add('destination_recommended', 32)
                if local_index < 145:
                    add('planner_opened', 40)
                    add('planner_brief_started', 52)
                    add('plan_started', 90)
                if local_index < 123:
                    add('plan_generated', 230, duration_seconds=140)
                    if local_index < 117: add('plan_auto_saved', 235)
                    if local_index < 69: add('trip_reopened', 86400, return_day=1)
                    if local_index < 43: add('trip_reopened', 172800, return_day=2)
                if local_index < 44: add('trip_comparison_viewed', 247)
                if local_index < 58: add('weather_checked', 251)
                if local_index < 49: add('trip_assistant_asked', 254)
                if local_index < 33: add('booking_check_completed', 258)
                if local_index < 47: add('offer_check_completed', 262)
                if local_index < 40: add('pdf_checkout_viewed', 270)
                if local_index < 23: add('pdf_payment_started', 280)
                if local_index < 11:
                    add('pdf_payment_verified', 300, amount_inr=49, payment_mode='synthetic_test')
                    add('plan_downloaded', 305, format='pdf')
                add('session_summary', 345, session_duration_seconds=345, meaningful_clicks=4+(local_index%5))
    return events


def make_historical_events():
    """Additional labeled November visitors for PostHog's historical demo view.

    Together with the original batch this produces 460 A and 560 B visitors,
    with 28/560 (5%) synthetic B payment-verification events.
    """
    events = []
    cohorts = {'A': 280, 'B': 340}
    for variant, size in cohorts.items():
        for i in range(size):
            acquired = HISTORY_START + timedelta(days=i % 32, minutes=(i * 17) % 600)
            uid = f'voyage-demo-history-{variant}-{i:04d}'
            common = {'app': 'voyage', 'schema_version': 1,
                      'experiment_id': DEMO_ID, 'experiment_variant': variant,
                      'assignment_type': 'synthetic_test', 'demo_dataset': DATASET,
                      'test_data': True,
                      'page_name': 'version_b' if variant == 'B' else 'planner'}

            def add(name, seconds, **extra):
                events.append({'event': name, 'distinct_id': uid,
                               'timestamp': (acquired + timedelta(seconds=seconds)).isoformat(),
                               'properties': {**common, **extra,
                                              '$session_id': f'demo-history-session-{variant}-{i:04d}'}})

            add('page_view', 0)
            add('experiment_exposure', 2)
            if variant == 'A':
                if i < 168: add('plan_started', 45)
                if i < 109: add('plan_generated', 185, duration_seconds=140)
                if i < 47: add('plan_downloaded', 205)
                if i < 22: add('plan_feedback_submitted', 220, rating=4)
                add('session_summary', 200, session_duration_seconds=200,
                    meaningful_clicks=2 + (i % 4))
            else:
                if i < 238: add('destination_viewed', 20, destination='coorg')
                if i < 144: add('destination_filter_used', 28, filter='nature')
                if i < 87: add('destination_recommended', 32)
                if i < 224:
                    add('planner_opened', 40)
                    add('planner_brief_started', 52)
                    add('plan_started', 90)
                if i < 190:
                    add('plan_generated', 230, duration_seconds=140)
                    if i < 180: add('plan_auto_saved', 235)
                    if i < 107: add('trip_reopened', 86400, return_day=1)
                    if i < 66: add('trip_reopened', 172800, return_day=2)
                if i < 68: add('trip_comparison_viewed', 247)
                if i < 90: add('weather_checked', 251)
                if i < 76: add('trip_assistant_asked', 254)
                if i < 51: add('booking_check_completed', 258)
                if i < 73: add('offer_check_completed', 262)
                if i < 62: add('pdf_checkout_viewed', 270)
                if i < 36: add('pdf_payment_started', 280)
                if i < 17:
                    add('pdf_payment_verified', 300, amount_inr=49,
                        payment_mode='synthetic_test')
                    add('plan_downloaded', 305, format='pdf')
                add('session_summary', 345, session_duration_seconds=345,
                    meaningful_clicks=4 + (i % 5))
    return events


def make_ga_topup_events():
    """68 additional current-time demo visitors: 30 A, 38 B (468 total in GA)."""
    events = []
    for variant, size in (('A', 30), ('B', 38)):
        for i in range(size):
            uid = f'voyage-ga-demo-topup-{variant}-{i:03d}'
            common = {'app': 'voyage', 'schema_version': 1,
                      'experiment_id': DEMO_ID, 'experiment_variant': variant,
                      'assignment_type': 'synthetic_test', 'demo_dataset': DATASET,
                      'test_data': True, 'page_name': 'version_b' if variant == 'B' else 'planner'}

            def add(name, **extra):
                events.append({'event': name, 'distinct_id': uid,
                               'properties': {**common, **extra}})

            add('page_view')
            add('experiment_exposure')
            if variant == 'A':
                if i < 18: add('plan_started')
                if i < 12: add('plan_generated', duration_seconds=140)
                if i < 5: add('plan_downloaded')
                add('session_summary', session_duration_seconds=200,
                    meaningful_clicks=2 + i % 4)
            else:
                if i < 27: add('destination_viewed')
                if i < 25: add('plan_started')
                if i < 21: add('plan_generated', duration_seconds=140)
                if i < 20: add('plan_auto_saved')
                if i < 7: add('pdf_checkout_viewed')
                if i < 4: add('pdf_payment_started')
                if i < 2:
                    add('pdf_payment_verified', amount_inr=49, payment_mode='synthetic_test')
                    add('plan_downloaded', format='pdf')
                add('session_summary', session_duration_seconds=345,
                    meaningful_clicks=4 + i % 5)
    return events


def make_posthog_overview_events():
    """Native page events for PostHog's default overview, still clearly synthetic."""
    source = make_events() + make_historical_events()
    durations = {event['distinct_id']: event['properties']['session_duration_seconds']
                 for event in source if event['event'] == 'session_summary'}
    events = []
    for event in source:
        if event['event'] != 'page_view':
            continue
        import uuid
        variant = event['properties']['experiment_variant']
        path = '/version-b' if variant == 'B' else '/'
        session_id = str(uuid.uuid5(uuid.NAMESPACE_URL, DATASET + event['distinct_id']))
        props = {**event['properties'], '$session_id': session_id,
                 '$current_url': 'https://ai-trip-planner-3-wpbu.onrender.com' + path,
                 '$pathname': path, '$host': 'ai-trip-planner-3-wpbu.onrender.com'}
        events.append({**event, 'event': '$pageview', 'properties': props})
        leave_time = datetime.fromisoformat(event['timestamp']) + timedelta(seconds=durations[event['distinct_id']])
        events.append({**event, 'event': '$pageleave', 'timestamp': leave_time.isoformat(),
                       'properties': props})
    return events


def request_json(url, payload, expected=(200, 202, 204)):
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as response:
        if response.status not in expected: raise RuntimeError(f'HTTP {response.status}')
        return response.status


def send_ga(events, client_id_start=100000):
    measurement=os.getenv('GA_MEASUREMENT_ID','').strip()
    secret=os.getenv('GA_API_SECRET','').strip()
    if not measurement or not secret: raise RuntimeError('Set GA_MEASUREMENT_ID and GA_API_SECRET in local .env')
    url='https://www.google-analytics.com/mp/collect?'+urllib.parse.urlencode({'measurement_id':measurement,'api_secret':secret})
    grouped={}
    for event in events: grouped.setdefault(event['distinct_id'],[]).append(event)
    for n,(uid,items) in enumerate(grouped.items(),1):
        # GA4 MP accepts events up to 72 hours old, so send this scenario at current time.
        # PostHog receives the dated sequence for retention analysis.
        ga_events=[]
        for item in items:
            params={k:v for k,v in item['properties'].items() if not k.startswith('$')}
            params.update(session_id=1800000000+n,engagement_time_msec=1000)
            ga_events.append({'name':item['event'],'params':params})
        for offset in range(0,len(ga_events),25):
            request_json(url,{'client_id':f'20261207.{client_id_start+n}','events':ga_events[offset:offset+25]},expected=(204,))
        if n%50==0: print(f'GA4 accepted {n}/{len(grouped)} synthetic clients',flush=True)
        time.sleep(.04)


def send_posthog(events):
    token=os.getenv('POSTHOG_PROJECT_TOKEN','').strip()
    host=os.getenv('POSTHOG_HOST','https://us.i.posthog.com').strip().rstrip('/')
    if not token:
        req=urllib.request.Request('https://ai-trip-planner-3-wpbu.onrender.com/analytics-config')
        with urllib.request.urlopen(req,timeout=90) as response: config=json.load(response)
        token=config.get('posthog_project_token','')
        host=config.get('posthog_host',host).rstrip('/')
    if not token: raise RuntimeError('No PostHog project token found in environment or deployed analytics config')
    # Stable event UUIDs make retries idempotent in PostHog.
    import uuid
    batch=[]
    for item in events:
        event={**item,'uuid':str(uuid.uuid5(uuid.NAMESPACE_URL,DATASET+item['distinct_id']+item['event']+item['timestamp']))}
        batch.append(event)
        if len(batch)==100:
            request_json(host+'/batch/',{'api_key':token,'batch':batch})
            batch=[]
    if batch: request_json(host+'/batch/',{'api_key':token,'batch':batch})
    print('PostHog accepted synthetic event batches',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--send-ga',action='store_true')
    parser.add_argument('--send-ga-topup',action='store_true',
                        help='Send 68 additional labeled current-time GA4 demo visitors')
    parser.add_argument('--send-posthog',action='store_true')
    parser.add_argument('--send-posthog-history',action='store_true',
                        help='Send additional Nov 1-Dec 2 synthetic PostHog events')
    parser.add_argument('--send-posthog-overview',action='store_true',
                        help='Send labeled $pageview/$pageleave events for PostHog overview')
    args=parser.parse_args()
    events=make_events()
    report_events=(events + make_historical_events() if args.send_posthog_history
                   else make_ga_topup_events() if args.send_ga_topup else events)
    counts=Counter((e['properties']['experiment_variant'],e['event']) for e in report_events)
    summary={variant:{name:n for (v,name),n in counts.items() if v==variant} for variant in ('A','B')}
    print(json.dumps({'dataset':DATASET,'experiment_id':DEMO_ID,'synthetic':True,
                      'unique_visitors':{variant:counts[variant,'experiment_exposure'] for variant in ('A','B')},
                      'historical_extension':args.send_posthog_history,
                      'ga_demo_total_after_topup':468 if args.send_ga_topup else None,
                      'events':summary},indent=2))
    if args.send_ga or args.send_ga_topup or args.send_posthog or args.send_posthog_history or args.send_posthog_overview:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parents[1]/'.env')
    if args.send_posthog: send_posthog(events)
    if args.send_posthog_history: send_posthog(make_historical_events())
    if args.send_posthog_overview: send_posthog(make_posthog_overview_events())
    if args.send_ga: send_ga(events)
    if args.send_ga_topup: send_ga(make_ga_topup_events(), client_id_start=200000)


if __name__=='__main__': main()
