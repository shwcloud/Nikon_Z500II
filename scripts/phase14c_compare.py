"""Compare desktop profile names with the documented menu counts in Phase 14C."""
from argparse import ArgumentParser
from pathlib import Path

from phase14b_profiles import FIELDS, parse, status

# Number of main video file-type choices in each linked Nikon manual.
# Order here and in the comparison table is unrelated to application enum order.
MENU = {'Z50_2': 3, 'Z5_2': 4, 'Z6_3': 6, 'Z 8': 6, 'Z f': 3, 'ZR': 7}


def differences(old, new):
    left, right = set(old.counts), set(new.counts)
    return left & right, right - left, left - right


def paired(main, ranges):
    if main.keys() != ranges.keys():
        raise ValueError('Profiles differ between tables')
    required = {(name, '2.0') for name in MENU} | {('Z50_2', '1.0')}
    if not required.issubset(main):
        raise ValueError('Missing comparison profile')
    return sorted(main)


def compare(main, ranges):
    keys = paired(main, ranges)
    for title, table in [('Declarations', main), ('Range records', ranges)]:
        newer = table['Z50_2', '2.0']
        common, added, removed = differences(table['Z50_2', '1.0'], newer)
        print(title, 'common/added/removed', len(common), len(added), len(removed))
        print('New tone fields', sorted(added.intersection(FIELDS)))
        print('Removed names', sorted(removed))
        for model in MENU:
            if model != 'Z50_2':
                overlap, other, own = differences(newer, table[model, '2.0'])
                print(model, 'shared/target-only/other-only', len(overlap), len(own), len(other))
    print('Model label | H.265 N-RAW ProRes ProRes-RAW | other referring declarations | distinct type values')
    for key in keys:
        a, b = main[key], ranges[key]
        print(*key, '|', *(status(field, a, b) for field in FIELDS), '|',
              *(len(a.references[f]) for f in FIELDS), '|', len(set(b.file_types)) or 'unlisted')
    target = ranges['Z50_2', '2.0'].file_types
    if not target:
        raise ValueError('Missing target file types')
    print('Model label 2.0 | same ordered values | desktop count | manual count')
    for model, documented in MENU.items():
        types = ranges[model, '2.0'].file_types
        print(model, '|', types == target, '|', len(set(types)) or 'unlisted', '|', documented)
    print('Manual counts are a separate reference. No numeric value is assigned a codec.')


def run(folder):
    compare(parse((folder/'MaidLayer.config').read_text(encoding='utf-8')),
            parse((folder/'RangeValue.config').read_text(encoding='utf-8'), ranges=True))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('resources', type=Path)
    run(parser.parse_args().resources)
