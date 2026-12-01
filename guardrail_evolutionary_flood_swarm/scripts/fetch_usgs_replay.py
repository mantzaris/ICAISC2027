#!/usr/bin/env python3
"""Retrieve preselected USGS observations; report coverage, never held-out values.

This script is data acquisition, not an experiment. Raw bytes and normalized
records stay in ignored work/usgs. Event selection precedes every retrieval.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sha = lambda data: hashlib.sha256(data).hexdigest()

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
    temporary.replace(path)

def fetch(url, destination):
    record = destination.with_suffix('.retrieval.json')
    if destination.exists() and record.exists():
        meta = json.loads(record.read_text())
        raw = destination.read_bytes()
        if meta['url'] != url or meta['sha256'] != sha(raw):
            raise ValueError('retained USGS response does not match request/hash')
        return json.loads(raw), meta
    request = urllib.request.Request(url, headers={'Accept': 'application/geo+json',
        'User-Agent': 'GPRME-civilian-research-replay/0.1'})
    with urllib.request.urlopen(request, timeout=90) as response:
        raw = response.read()
        headers = {k.lower(): v for k, v in response.headers.items()
                   if k.lower() in {'content-type', 'etag', 'last-modified',
                                    'x-ratelimit-limit', 'x-ratelimit-remaining'}}
    data = json.loads(raw)
    if data.get('type') != 'FeatureCollection':
        raise ValueError('USGS response is not a FeatureCollection')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
    meta = {'url': url, 'retrieved_at_utc': datetime.now(timezone.utc).isoformat(),
            'path': str(destination.relative_to(ROOT)), 'sha256': sha(raw),
            'bytes': len(raw), 'headers': headers}
    dump(record, meta)
    return data, meta

def numeric(value):
    if value is None: return None
    try: result = float(value)
    except (TypeError, ValueError): return None
    return result if math.isfinite(result) else None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--selection', default='configs/usgs_event_selection.json')
    args = parser.parse_args()
    selection_path = ROOT / args.selection
    selection = json.loads(selection_path.read_text())
    event_groups = [row['event_group'] for row in selection['events']]
    if len(event_groups) != len(set(event_groups)):
        raise ValueError('one station per independent event group required')
    base = selection['api_base']; events = selection['events']
    sites = [row['site'] for row in events]
    if len(sites) != len(set(sites)): raise ValueError('basin/site reuse requires explicit cluster design')
    query = {'f': 'json', 'limit': 100,
             'filter': 'monitoring_location_number IN (' + ','.join(repr(site) for site in sites) + ')',
             'filter-lang': 'cql2-text'}
    metadata, retrieval = fetch(base+'/monitoring-locations/items?'+urllib.parse.urlencode(query),
                               ROOT/f'work/usgs/raw/locations-{sha(selection_path.read_bytes())[:12]}.json')
    locations = {f['id']: f for f in metadata['features']}
    manifest = {'schema': 1, 'status': 'data_acquisition_coverage_only',
        'confirmatory_outcomes_accessed': False, 'controller_evaluations': 0,
        'selection_path': args.selection, 'selection_sha256': sha(selection_path.read_bytes()),
        'location_retrieval': retrieval, 'api_version': 'v1', 'events': [],
        'limits': ['Historical observed values may include later USGS revisions; publication/delivery times are unavailable.',
                   'Replay assumes availability at recorded observation time; it does not reproduce USGS telemetry latency.',
                   'One station stream per basin/event drives a synthetic spatial world; not validated hydrodynamics.',
                   'Two stochastic realizations of an event are nested replicates, never additional independent events.',
                   'Only coverage metadata is displayed for held-out events. No controller outcomes are evaluated.']}
    hucs = defaultdict(list)
    for event in events:
        station = 'USGS-'+event['site']; location = locations[station]
        props = location['properties']; huc = str(props['hydrologic_unit_code'])[:8]
        hucs[huc].append(event['id'])
        if len(hucs[huc]) > 1: raise ValueError('basin overlap in one-event-per-basin selection')
        query = {'f': 'json', 'limit': 10000, 'monitoring_location_id': station,
                 'datetime': event['start']+'T00:00:00Z/'+event['end']+'T00:00:00Z',
                 'filter': "parameter_code IN ('00060','00065')", 'filter-lang': 'cql2-text'}
        url = base+'/continuous/items?'+urllib.parse.urlencode(query)
        features = []; pages = []; seen = set()
        while url:
            if url in seen: raise ValueError('USGS pagination cycle')
            seen.add(url)
            if urllib.parse.urlsplit(url).netloc != 'api.waterdata.usgs.gov':
                raise ValueError('unexpected USGS pagination host')
            data, page = fetch(url, ROOT/f"work/usgs/raw/{event['id']}-page{len(pages):03d}.json")
            features.extend(data['features']); pages.append(page)
            links = [link['href'] for link in data.get('links',[]) if link.get('rel') == 'next']
            if len(links)>1: raise ValueError('ambiguous next page')
            url = urllib.parse.urljoin(url, links[0]) if links else None
        groups = defaultdict(list)
        for feature in features:
            p = feature['properties']
            if p['monitoring_location_id'] != station or p['parameter_code'] not in selection['parameter_codes']:
                raise ValueError('API filter mismatch')
            groups[(p['parameter_code'],p['time_series_id'])].append({
                'observation_id': feature['id'], 'station_id': station, 'parameter_code':p['parameter_code'],
                'time_series_id':p['time_series_id'], 'time':p['time'], 'value':numeric(p['value']),
                'raw_value':p['value'], 'unit':p['unit_of_measure'], 'approval_status':p['approval_status'],
                'qualifier':p.get('qualifier'), 'last_modified':p.get('last_modified'),
                'statistic_id':p.get('statistic_id'), 'method_category':p.get('method_category')})
        series = []
        for (parameter, series_id), observations in sorted(groups.items()):
            observations.sort(key=lambda row:(row['time'],row['observation_id']))
            stamps = [row['time'] for row in observations]
            if len(stamps)!=len(set(stamps)): raise ValueError('duplicate time in a USGS series')
            times = [datetime.fromisoformat(x.replace('Z','+00:00')).timestamp() for x in stamps]
            units = sorted({row['unit'] for row in observations})
            expected = selection['normalization']['units_by_parameter'][parameter]
            canonical_units = ['ft3/s' if unit == 'ft^3/s' else unit for unit in units]
            if canonical_units != [expected]: raise ValueError(f'unit mismatch for {parameter}: {units}')
            raw = ''.join(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n' for row in observations).encode()
            encoded = gzip.compress(raw,mtime=0)
            path = ROOT/f"work/usgs/normalized/{event['id']}-{parameter}-{series_id}.jsonl.gz"
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(encoded)
            series.append({'parameter_code':parameter,'time_series_id':series_id,'path':str(path.relative_to(ROOT)),
                'sha256':sha(encoded),'decoded_sha256':sha(raw),'points':len(observations),
                'nonmissing_points':sum(row['value'] is not None for row in observations),
                'missing_points':sum(row['value'] is None for row in observations),
                'first_time':stamps[0] if stamps else None,'last_time':stamps[-1] if stamps else None,
                'maximum_sampling_gap_seconds':max((b-a for a,b in zip(times,times[1:])),default=None),
                'unit':units[0],'canonical_unit':expected,'approval_counts':dict(Counter(str(row['approval_status']) for row in observations)),
                'qualifier_counts':dict(Counter(json.dumps(row['qualifier'],sort_keys=True) for row in observations))})
        selected = {}
        for parameter in selection['parameter_codes']:
            options = sorted([s for s in series if s['parameter_code']==parameter],
                             key=lambda row:(-row['nonmissing_points'],row['time_series_id']))
            if options and options[0]['nonmissing_points'] >= selection['coverage_policy']['minimum_nonmissing_points_per_parameter']:
                selected[parameter] = options[0]['time_series_id']
        manifest['events'].append({**event,'monitoring_location_id':station,
            'station_name':props['monitoring_location_name'],'hydrologic_unit_code':props['hydrologic_unit_code'],
            'basin_huc8':huc,'coordinates':location['geometry']['coordinates'],
            'retrievals':pages,'series':series,'selected_series':selected,
            'selection_rule':'Most nonmissing coverage per parameter; lexical series ID tie; no value magnitude or service outcome used.',
            'replay_parameter': '00065' if '00065' in selected else ('00060' if '00060' in selected else None),
            'coverage_status':'available' if selected else 'unavailable_retained_without_substitution'})
        dump(ROOT/'data/manifests/usgs_data_manifest.json',manifest)
        print(event['id'], 'coverage', {x['parameter_code']:x['nonmissing_points'] for x in series},flush=True)
    manifest['independent_event_groups'] = len(event_groups)
    manifest['heldout_available_events'] = sum(row['split']=='heldout_external' and row['replay_parameter'] is not None for row in manifest['events'])
    manifest['development_available_events'] = sum(row['split']=='development' and row['replay_parameter'] is not None for row in manifest['events'])
    manifest['status']='frozen_event_split_data_acquired_coverage_only'
    dump(ROOT/'data/manifests/usgs_data_manifest.json',manifest)
    print('Complete; held-out values/outcomes not displayed.')

if __name__=='__main__': main()
