"""Independent desktop metadata examples. No manufacturer files required."""
import unittest

from phase14b_profiles import FIELDS, PREFIX, parse, status


def field(name, text=''):
    return f'<capability:{PREFIX}{name}-42>{text}</capability>'


def main(rows, model='Z50_2', label='2.0'):
    return f'<model:{model}><version>{label}</version>{rows}</model>'


def group(rows, label='2.0'):
    return f'<version:{label}>{rows}</version>'


def ranges(rows):
    return f'<model:Z50_2>{rows}</model>'


class TestProfiles(unittest.TestCase):
    def test_cross_table_states(self):
        key = ('Z50_2', '2.0')
        a = parse(main(field(FIELDS[0])+field(FIELDS[1])))[key]
        b = parse(ranges(group(field(FIELDS[0])+field(FIELDS[3]))), ranges=True)[key]
        self.assertEqual([status(f, a, b) for f in FIELDS], ['DR','D-','--','-R'])

    def test_references_are_not_declarations(self):
        text = f'<observercapability:{PREFIX}{FIELDS[1]}-12></observercapability>'
        a = parse(main(field('Other',text)))[('Z50_2','2.0')]
        self.assertNotIn(FIELDS[1], a.counts)
        self.assertEqual(a.references[FIELDS[1]], {'Other'})

    def test_isolated_versions(self):
        a = parse(ranges(group(field('First'),'1.0')+group(field('Second'))),ranges=True)
        self.assertEqual(set(a['Z50_2','1.0'].counts), {'First'})
        self.assertEqual(set(a['Z50_2','2.0'].counts), {'Second'})

    def test_duplicate_model_rejected(self):
        with self.assertRaises(ValueError):
            parse(main(field('A'))+main(field('B')))

    def test_ambiguous_and_truncated(self):
        for text in (main(field(FIELDS[0])*2), main(field('X'))[:-2],
                     main('<capability:unknown>'), main('')):
            with self.assertRaises(ValueError):
                parse(text)

    def test_comments_and_different_body(self):
        a = parse(main(field('A'),'Z 50') + main(field('B')+'<!--'+field('C')+'-->'))
        self.assertEqual(list(a), [('Z50_2','2.0')])
        self.assertEqual(set(a['Z50_2','2.0'].counts), {'B'})

    def test_enumeration_keeps_order(self):
        a = parse(ranges(group(field('MovieFileType','<value:enum>9,7,8</value>'))),
                  ranges=True)
        self.assertEqual(a['Z50_2','2.0'].file_types, (9,7,8))


if __name__ == '__main__':
    unittest.main()
