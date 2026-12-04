#!/usr/bin/env python3
"""Deduplicate Apple.yaml: drop domain_set entries covered by domain_suffix_set.

Apple.yaml is fully user-managed (its only upstream, MagicRule, is too
polluted to filter reliably), so no sync step generates it. This script
is the scripted way to clean it: a domain_set entry is redundant when
an entry of domain_suffix_set already matches it (exact or parent
suffix), because the suffix rule matches the domain and all its
subdomains. Run it whenever Apple.yaml is edited by hand:

  python3 scripts/dedup-apple.py [--file Apple.yaml]

It rewrites the file in place, preserving comments, order and every
other section. Exit 0. Nothing is written when nothing was removed.
"""
import argparse
import os
import re
import sys

import yaml

ENTRY_RE = re.compile(r'^(\s*)- (\S+)\s*$')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--file', default=None,
                        help='Apple.yaml path (default: repo root)')
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)
    path = args.file or os.path.join(repo_root, 'Apple.yaml')
    if not os.path.exists(path):
        print(f'SKIP: {path} not found', file=sys.stderr)
        return 0

    with open(path, 'r', encoding='utf-8') as f:
        original = f.read()
    data = yaml.safe_load(original)
    if not isinstance(data, dict):
        print('SKIP: could not parse Apple.yaml', file=sys.stderr)
        return 0
    suffixes = {str(s).lower() for s in data.get('domain_suffix_set', [])}
    if not suffixes:
        print('SKIP: no domain_suffix_set in Apple.yaml', file=sys.stderr)
        return 0

    removed = []
    out = []
    current_key = None
    for line in original.splitlines():
        if line.startswith('domain_set:'):
            current_key = 'domain_set'
            out.append(line)
            continue
        if line.startswith('domain_suffix_set:'):
            current_key = 'domain_suffix_set'
            out.append(line)
            continue
        if re.match(r'^[a-z_]+:', line):
            current_key = None
            out.append(line)
            continue
        if current_key == 'domain_set':
            m = ENTRY_RE.match(line)
            if m:
                d = m.group(2).lower()
                if any(d == s or d.endswith('.' + s) for s in suffixes):
                    removed.append(d)
                    continue
        out.append(line)

    if not removed:
        print(f'UNCHANGED Apple.yaml: no domain_set entries covered '
              f'by domain_suffix_set')
        return 0
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    print(f'DEDUPED Apple.yaml: removed {len(removed)} domain_set entries '
          f'covered by domain_suffix_set')
    return 0


if __name__ == '__main__':
    sys.exit(main())
