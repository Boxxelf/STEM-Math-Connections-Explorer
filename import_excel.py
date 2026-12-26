#!/usr/bin/env python3
"""
Import the "Topic lists and rationales" Excel workbooks into the explorer.

    pip install openpyxl
    python3 import_excel.py --cs "CS Topic lists and rationales_MMDDYY.xlsx" \
                            --me "MechE Topic lists and rationales_MMDDYY.xlsx" \
                            --me-out "resources/MechE-Calc connections_MMDDYY"

Either workbook may be given on its own. The Excel file is the source of truth:
rationales of the imported track are replaced, not merged. Graph nodes and edges
are never added or removed. Nodes are matched by topic code (Lim1, Der1, ...), so
a calculus topic can be renamed in Excel; the hard-coded topic names in app.js and
meche/app-meche.js must then be renamed too (the script stops and says so).

Everything is validated before any file is written.

The ME "Retrieval Sources" column holds internal reviewer notes and is left out of
the exported CSVs. Do not commit the ME workbook itself for the same reason.
"""

import argparse
import csv
import io
import json
import re
import sys
import warnings
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent
CALC_CSV = 'Calculus topic list-Table 1.csv'

CS_SHEETS = {
    'ML-Calc': 'Machine Learning',
    'Alg-Calc': 'Algorithms',
    'AI-Calc': 'Artificial Intelligence',
    'CG-Calc': 'Computer Graphics',
}
ME_SHEETS = {
    'Ctrl-Calc': 'Control Systems',
    'Dyn-Calc': 'Dynamics',
    'FM-Calc': 'Fluid Mechanics',
    'HT-Calc': 'Heat Transfer',
    'MoM-Calc': 'Mechanics of Materials',
}


def repair(text):
    """Undo UTF-8 text that was opened as Mac Roman (e.g. 'Na√Øve' -> 'Naïve')."""
    def fix(match):
        try:
            return match.group().encode('mac_roman').decode('utf-8')
        except UnicodeError:
            return match.group()
    return re.sub(r'[^\x00-\x7f]{2,}', fix, text)


def key(text):
    """Comparison key: ignores curly/straight apostrophes and extra whitespace."""
    return ' '.join(text.replace('’', "'").replace('‘', "'").split())


def read_workbook(path):
    warnings.simplefilter('ignore')
    book = openpyxl.load_workbook(path, data_only=True)
    sheets = {}
    for sheet in book:
        rows = [['' if c is None else repair(str(c).strip()) for c in row]
                for row in sheet.iter_rows(values_only=True)]
        rows = [r for r in rows if any(r)]
        if rows:
            sheets[sheet.title] = [dict(zip(rows[0], r)) for r in rows[1:]]
    return sheets


def load_track(sheets, topic_sheet, topic_column, course_by_sheet, errors):
    """Return (calculus rows, topic list, {sheet: connection rows}), collecting errors."""
    calculus = sheets['Calculus topic list']
    topics = [(r['Course'], r['Topic Name']) for r in sheets[topic_sheet]]
    calc_names = {key(r['Topic Name']): r['Topic Name'] for r in calculus}
    topic_names = {(c, key(t)): t for c, t in topics}

    for course in {c for c, _ in topics} ^ set(course_by_sheet.values()):
        errors.append(f'{topic_sheet}: course "{course}" has no matching sheet or no topics')

    connections = {}
    for sheet, course in course_by_sheet.items():
        seen = set()
        for row in sheets[sheet]:
            calc, topic = key(row['Calculus topic']), key(row[topic_column])
            where = f'{sheet}: {calc} / {topic}'
            if calc not in calc_names:
                errors.append(f'{where}: unknown calculus topic')
            if (course, topic) not in topic_names:
                errors.append(f'{where}: topic not in "{topic_sheet}"')
            if not row['Rationale']:
                errors.append(f'{where}: empty rationale')
            if (calc, topic) in seen:
                errors.append(f'{where}: duplicate connection')
            seen.add((calc, topic))
            # Use the exact spelling of the topic lists: the web app matches on it.
            row['Calculus topic'] = calc_names.get(calc, calc)
            row[topic_column] = topic_names.get((course, topic), topic)
        connections[sheet] = sheets[sheet]
    return calculus, topics, connections


def build_graph(path, calculus, connections, topic_column, course_by_sheet, errors):
    """Return the JSON text of the graph with names and rationales refreshed."""
    raw = path.read_text(encoding='utf-8')
    graph = json.loads(raw)
    by_code = {r['Topic Code']: r for r in calculus}
    codes = [n['topicCode'] for n in graph['nodes']]
    if sorted(codes) != sorted(by_code):
        errors.append(f'{path.name}: topic codes differ from Excel: '
                      f'{sorted(set(codes) ^ set(by_code))}')
        return None

    for node in graph['nodes']:
        info = by_code[node['topicCode']]
        node['label'] = node['topicName'] = info['Topic Name']
        node['course'] = info['Course']
        node['coreIdea'] = info['Core Idea']
        rationales = {}
        for sheet, course in course_by_sheet.items():
            items = [{'cs_topic': r[topic_column], 'rationale': r['Rationale']}
                     for r in connections[sheet]
                     if r['Calculus topic'] == info['Topic Name']]
            if items:
                rationales[course] = items
        node['rationales'] = rationales
        node['cs_categories'] = list(rationales)

    indent = len(re.search(r'\n( +)', raw).group(1))
    return json.dumps(graph, indent=indent, ensure_ascii=False) + ('\n' if raw.endswith('\n') else '')


def check_app_names(path, calculus, errors):
    """The apps hard-code code -> name pairs that override the CSV; keep them aligned."""
    names = {r['Topic Code']: key(r['Topic Name']) for r in calculus}
    pairs = re.findall(r"topicCode: '(\w+)',\s*topicName: (?:'([^'\n]*)'|\"([^\"\n]*)\")",
                       path.read_text(encoding='utf-8'))
    for code, single, double in pairs:
        name = key(single or double)
        if names.get(code) != name:
            errors.append(f'{path.relative_to(ROOT)}: {code} is "{name}", '
                          f'Excel has "{names.get(code)}"')


def csv_text(header, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


def table(columns, rows):
    return csv_text(columns, [[r[c] for c in columns] for r in rows])


def main():
    parser = argparse.ArgumentParser(description='Import topic/rationale workbooks.')
    parser.add_argument('--cs', type=Path, help='CS workbook (.xlsx)')
    parser.add_argument('--me', type=Path, help='MechE workbook (.xlsx)')
    parser.add_argument('--me-out', type=Path,
                        help='folder for the downloadable ME CSVs (required with --me)')
    args = parser.parse_args()
    if not (args.cs or args.me):
        parser.error('give --cs and/or --me')
    if args.me and not args.me_out:
        parser.error('--me needs --me-out')

    errors, outputs, summary, calculus_lists = [], {}, [], []

    if args.cs:
        calculus, topics, conns = load_track(
            read_workbook(args.cs), 'CS topic lists', 'CS topic', CS_SHEETS, errors)
        calculus_lists.append(calculus)
        columns = ['Calculus course', 'Calculus topic', 'CS topic', 'Strength',
                   'Rationale', 'Retrieval Sources']
        outputs[ROOT / 'CS topic lists-Table 1.csv'] = csv_text(
            ['Course', 'Topic Name', '', '', ''], [[c, t, '', '', ''] for c, t in topics])
        for sheet, rows in conns.items():
            outputs[ROOT / f'{sheet}-Table 1.csv'] = table(columns, rows)
        graph = ROOT / 'graph_data.json'
        outputs[graph] = build_graph(graph, calculus, conns, 'CS topic', CS_SHEETS, errors)
        check_app_names(ROOT / 'app.js', calculus, errors)
        summary += [(CS_SHEETS[s], len(r)) for s, r in conns.items()]

    if args.me:
        calculus, topics, conns = load_track(
            read_workbook(args.me), 'MechE topic lists', 'MechE topic', ME_SHEETS, errors)
        calculus_lists.append(calculus)
        columns = ['Calculus course', 'Calculus topic', 'MechE topic', 'Strength', 'Rationale']
        topic_csv = csv_text(['Course', 'Topic Name', '', '', ''],
                             [[c, t, '', '', ''] for c, t in topics])
        outputs[ROOT / 'ME topic lists.csv'] = topic_csv
        outputs[args.me_out / 'ME topic list-Table 1.csv'] = topic_csv
        for sheet, rows in conns.items():
            outputs[args.me_out / f'{sheet}-Table 1.csv'] = table(columns, rows)
        graph = ROOT / 'meche' / 'graph_data_meche.json'
        outputs[graph] = build_graph(graph, calculus, conns, 'MechE topic', ME_SHEETS, errors)
        check_app_names(ROOT / 'meche' / 'app-meche.js', calculus, errors)
        summary += [(ME_SHEETS[s], len(r)) for s, r in conns.items()]

    if len(calculus_lists) == 2 and calculus_lists[0] != calculus_lists[1]:
        errors.append('The two workbooks have different "Calculus topic list" sheets')
    calc_csv = table(list(calculus_lists[0][0]), calculus_lists[0])
    outputs[ROOT / CALC_CSV] = calc_csv
    if args.me:
        outputs[args.me_out / CALC_CSV] = calc_csv

    if errors:
        print('Nothing written. Fix these first:', *errors, sep='\n  - ')
        return 1

    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='')
    for course, count in summary:
        print(f'{course}: {count} connections')
    print(f'Wrote {len(outputs)} files')
    return 0


if __name__ == '__main__':
    sys.exit(main())
