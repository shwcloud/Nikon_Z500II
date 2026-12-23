"""Read two local NX Tether text tables. No application launch or camera access."""
import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re

MODELS = ('Z50_2', 'Z5_2', 'Z6_3', 'Z 8', 'Z f', 'ZR')
FIELDS = ('MovieH265ToneMode', 'MovieNRaw12bitToneMode',
          'MovieProResToneMode', 'MovieProResRawHq12bitToneMode')
PREFIX = 'kNkMAIDCapability_'
CAP = re.compile(r'<capability:kNkMAIDCapability_(\w+)-\d+>(.*?)</capability>', re.S)
MODEL = re.compile(r'<model:([^>]+)>(.*?)</model>', re.S)
VERSION = re.compile(r'<version:([^>]+)>(.*?)</version>', re.S)
STARTUP = re.compile(r'boot|resetvector|memorymap|dram|sdram|uart|loadaddress|entrypoint|devicetree|gicv', re.I)


@dataclass
class Summary:
    counts: Counter
    references: dict
    file_types: tuple


def summarize(body):
    rows = CAP.findall(body)
    if not rows or len(rows) != body.count('<capability:') or len(rows) != body.count('</capability>'):
        raise ValueError('Unrecognized or incomplete capability list')
    names = Counter(name for name, _ in rows)
    if any(names[key] > 1 for key in (*FIELDS, 'MovieFileType')):
        raise ValueError('Ambiguous video field')
    refs = {field: set() for field in FIELDS}
    file_types = ()
    for name, text in rows:
        if name == 'MovieFileType':
            items = re.findall(r'<value:enum>([^<>]+)</value>', text)
            if len(items) > 1:
                raise ValueError('Ambiguous file type list')
            if items:
                file_types = tuple(int(x) for x in items[0].split(','))
        for key in refs:
            if name != key and PREFIX + key + '-' in text:
                refs[key].add(name)
    return Summary(names, refs, file_types)


def parse(text, ranges=False):
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    blocks = MODEL.findall(text)
    if not blocks or len(blocks) != text.count('<model:') or len(blocks) != text.count('</model>'):
        raise ValueError('Incomplete model blocks')
    result = {}
    for model, block in blocks:
        if model not in MODELS:
            continue
        if ranges:
            versions = VERSION.findall(block)
            if not versions or len(versions) != block.count('<version:') or len(versions) != block.count('</version>'):
                raise ValueError('Incomplete range versions')
        else:
            labels = re.findall(r'<version>([^<>]+)</version>', block)
            if len(labels) != 1:
                raise ValueError('Expected one profile label')
            versions = [(labels[0], block)]
        for version, body in versions:
            key = (model, version)
            if key in result:
                raise ValueError('Duplicate model and profile')
            result[key] = summarize(body)
    return result


def status(field, main, ranges):
    """D = declared, R = range record. Never convert this into a camera feature flag."""
    return ('D' if field in main.counts else '-') + ('R' if field in ranges.counts else '-')


def report(main, ranges):
    print('D declaration, R range record, - absent in that table')
    print('Model/profile | distinct names D/R | H.265 N-RAW ProRes ProRes-RAW | file type count')
    for model in MODELS:
        for version in (('1.0','2.0') if model == 'Z50_2' else ('2.0',)):
            key = (model, version)
            if key not in main or key not in ranges:
                raise ValueError('Expected comparison profile missing')
            a, b = main[key], ranges[key]
            fields = ' '.join(status(field, a, b) for field in FIELDS)
            count = len(set(b.file_types)) if b.file_types else 'unlisted'
            print(f'{model}/{version} | {len(a.counts)}/{len(b.counts)} | {fields} | {count}')
            if model == 'Z50_2':
                print('  Other declarations referencing each field:',
                      [len(a.references[f]) for f in FIELDS])
                print('  Startup-name matches:', sum(bool(STARTUP.search(x)) for x in a.counts.keys() | b.counts.keys()))
    target = ranges['Z50_2', '2.0'].file_types
    if not target:
        raise ValueError('Missing target file type list')
    print('Same ordered file type list at label 2.0:',
          [m for m in MODELS[1:] if ranges[m,'2.0'].file_types == target])
    print('Desktop metadata only. No camera capability or firmware version inferred.')


def run(resources):
    main = parse((resources/'MaidLayer.config').read_text(encoding='utf-8'))
    ranges = parse((resources/'RangeValue.config').read_text(encoding='utf-8'), ranges=True)
    report(main, ranges)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resources', type=Path, help='Local directory with both configuration files')
    run(parser.parse_args().resources)
