#!/usr/bin/env python3
"""The keyboard shortcuts, in one table, written into every place that lists them.

  shortcuts.py         writes the lists: #keys-panel in public/index.html, the tables in
                       docs/keyboard-shortcuts.md and the Quick start table in README.md
  shortcuts.py check   for CI: fails when any of them differs from what this table gives

Each list sits between `<!-- shortcuts: NAME -->` and `<!-- /shortcuts -->`. To change a shortcut, change
its handler in public/app.js and its row here, then run this. Button titles such as "Diff layout (s)" are
still written by hand in index.html.
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CTRL = 'Ctrl+click'

# (scope, keys, text, options). scope: 'repo', 'folder' or 'both'. keys: a list of alternatives, each a list of
# keys. text: markdown, as docs/keyboard-shortcuts.md shows it; the panel drops links and lowercases the first
# letter (unless keep_case). readme: the row's wording in README.md's Quick start, for the few rows it lists.
NAVIGATE = [
    ('repo', [['j', 'k'], ['n', 'p']], 'Next / previous changed file',
     {'readme': 'step to the next / previous changed file'}),
    ('folder', [['j', 'k'], ['n', 'p']], 'Next / previous file', {}),
    ('repo', [['Esc']], 'Back to all changes', {'readme': 'go back to all of them'}),
    ('folder', [['Esc']], "Back to the folder's README", {}),
    ('both', [['/']], 'Filter files', {}),
    ('repo', [[CTRL]], '[Go to definition](features.md#-go-to-definition) (browser Back returns)',
     {'readme': 'go to a definition'}),
    ('folder', [[CTRL]], "Go to a definition among the folder's files", {}),
]
TREE = [
    ('both', [['Tab']], 'Move into the list', {}),
    ('both', [['↑', '↓']], 'Previous / next row', {}),
    ('both', [['→']], 'Open a folder', {}),
    ('both', [['←']], 'Close a folder; on a file or a closed folder, move up to its parent folder', {}),
    ('both', [['Home', 'End']], 'First / last row', {}),
    ('repo', [['Enter', 'Space']], 'Open the row', {}),
    ('folder', [['Enter', 'Space']], 'Open the row; on a folder, also show its README', {}),
]
VIEW = [
    ('repo', [['f']], 'Diff → file → preview (markdown), image (SVG) or diagram (Mermaid)', {}),
    ('folder', [['f']], 'File ↔ preview (markdown), image (SVG) or diagram (Mermaid)', {}),
    ('repo', [['s']], 'Split / unified', {}),
    ('both', [['w']], 'Wrap long lines / scroll sideways', {}),
    ('repo', [['1', '2', '3']], 'Changes / History / Branch',
     {'keep_case': True, 'readme': 'switch between Changes, History and Branch'}),
    ('both', [['r']], 'Refresh', {}),
    ('both', [['?']], 'Show or hide the shortcut list', {'readme': 'list every shortcut'}),
]


def md_keys(keys, main_only=False):
    def group(g):
        return 'Ctrl+click (⌘+click)' if g == [CTRL] else ' '.join(f'`{k}`' for k in g)
    out = group(keys[0])
    if len(keys) > 1 and not main_only:
        out += ' (or ' + ' or '.join(group(g) for g in keys[1:]) + ')'
    return out


def html_keys(keys):
    def group(g):
        return '<kbd>Ctrl</kbd>/<kbd>⌘</kbd>+click' if g == [CTRL] else ' '.join(f'<kbd>{html.escape(k)}</kbd>' for k in g)
    return ' <span class="muted">or</span> '.join(group(g) for g in keys)


def panel_text(text, opts):
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    if not opts.get('keep_case'):
        text = text[0].lower() + text[1:]
    return html.escape(text, quote=False)


def table(head, rows):
    return '\n'.join([f'| {head[0]} | {head[1]} |', '|---|---|', *(f'| {k} | {t} |' for k, t in rows)])


def in_repo(rows):
    return [r for r in rows if r[0] != 'folder']


def panel():
    out = []
    for title, rows in (('Navigate', NAVIGATE), (None, TREE), ('View', VIEW)):
        out.append(f'<h3>{title}</h3>' if title else
                   '<h3><span class="repo-only">File tree and commit list</span><span class="folder-only">File tree</span></h3>')
        out.append('<dl>')
        for scope, keys, text, opts in rows:
            cls = '' if scope == 'both' else f' class="{scope}-only"'
            out.append(f'  <dt{cls}>{html_keys(keys)}</dt><dd{cls}>{panel_text(text, opts)}</dd>')
        out.append('</dl>')
    return '\n'.join('      ' + line for line in out)


def folder_table():
    rows = [(md_keys(k), t) for s, k, t, _ in NAVIGATE + VIEW if s == 'folder']
    rows += [(md_keys(k) + ' in the tree', t) for s, k, t, _ in TREE if s == 'folder']
    folder_keys = [k for s, k, _, _ in NAVIGATE + VIEW if s == 'folder']
    same = [k for s, k, _, _ in NAVIGATE + VIEW if s == 'both']
    none = [k for s, k, _, _ in NAVIGATE + VIEW if s == 'repo' and k not in folder_keys]
    flat = lambda keys: ' '.join(md_keys(k) for k in keys)
    rows += [(flat(same), 'As in a repo'), (flat(none), 'Nothing')]
    return table(('Keys', 'What they do'), rows)


def blocks():
    return {
        'public/index.html': {'panel': panel()},
        'docs/keyboard-shortcuts.md': {
            'repo': table(('Keys', 'What they do'), [(md_keys(k), t) for _, k, t, _ in in_repo(NAVIGATE + VIEW)]),
            'tree': table(('Keys', 'What they do'), [(md_keys(k), t) for _, k, t, _ in in_repo(TREE)]),
            'folder': folder_table(),
        },
        'README.md': {
            'readme': table(('Press', 'To'), [(md_keys(k, main_only=True), o['readme'])
                                              for _, k, _, o in NAVIGATE + VIEW if 'readme' in o]),
        },
    }


def main():
    check = sys.argv[1:] == ['check']
    if sys.argv[1:] not in ([], ['check']):
        sys.exit(__doc__)
    stale = []
    for name, parts in blocks().items():
        path = ROOT / name
        old = path.read_text(encoding='utf-8')
        new = old
        for part, body in parts.items():
            pattern = re.compile(rf'(<!-- shortcuts: {part} -->\n)(.*?)(\n[ \t]*<!-- /shortcuts -->)', re.S)
            if len(pattern.findall(new)) != 1:
                sys.exit(f'{name}: expected one <!-- shortcuts: {part} --> ... <!-- /shortcuts --> block')
            new = pattern.sub(lambda m: m[1] + body + m[3], new)
        if new != old:
            stale.append(name)
            if not check:
                path.write_text(new, encoding='utf-8')
    if check and stale:
        sys.exit('Out of date with .github/scripts/shortcuts.py (run it to update): ' + ', '.join(stale))
    if not check:
        print('Updated: ' + ', '.join(stale) if stale else 'Already up to date')


if __name__ == '__main__':
    main()
