"""Build the profile chart using GitHub Linguist byte counts for public originals."""
import json
import os
from collections import Counter
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

owner = 'aadity-dev'

def get(path):
    req = Request('https://api.github.com/' + path, headers={
        'Accept': 'application/vnd.github+json',
        'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
        'User-Agent': 'profile-language-summary'})
    with urlopen(req, timeout=25) as response:
        return json.load(response)

# Include source languages only. Notebook documents, markup, stylesheets,
# configuration and build files must never enter the denominator or Other.
programming = {
    'Python', 'C', 'C++', 'C#', 'Java', 'JavaScript', 'TypeScript', 'Go',
    'Rust', 'Ruby', 'PHP', 'Swift', 'Kotlin', 'Dart', 'Scala', 'R', 'Julia',
    'MATLAB', 'Lua', 'Perl', 'Shell', 'PowerShell', 'Haskell', 'Elixir',
    'Erlang', 'Clojure', 'F#', 'OCaml', 'Objective-C', 'Objective-C++',
    'Assembly', 'Fortran', 'Zig', 'Nim', 'Groovy', 'Solidity', 'CUDA',
    'Visual Basic .NET', 'Pascal', 'GDScript', 'Haxe', 'D', 'Crystal',
}
counts = Counter()
page = 1
while True:
    repos = get(f'users/{owner}/repos?type=owner&per_page=100&page={page}')
    for repo in repos:
        if repo['private'] or repo['fork'] or repo['name'].lower() == owner:
            continue
        data = get(f"repos/{owner}/{repo['name']}/languages")
        print(repo['name'], data)
        counts.update({lang: size for lang, size in data.items() if lang in programming})
    if len(repos) < 100:
        break
    page += 1

total = sum(counts.values())
if not total:
    raise RuntimeError('No language data')
rows = counts.most_common(6 if len(counts) <= 6 else 5)
other = total - sum(n for _, n in rows)
if other:
    rows.append(('Other', other))
palette = ['#418bd3','#ee9842','#20b69a','#a27aed','#e66187','#8896a8']
labels = [(escape(name), 100 * n / total) for name, n in rows]
title = ', '.join(f'{name} {p:.1f}%' for name,p in labels)
svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="89" viewBox="0 0 600 89" role="img">
<title>{title}</title>
<style>
text{{font:500 14px Arial,sans-serif;fill:#344255}}
@media(prefers-color-scheme:dark){{text{{fill:#e0e6ef}}}}
@keyframes slide{{from{{transform:translateX(-90px)}}to{{transform:translateX(620px)}}}}
@media(prefers-reduced-motion:no-preference){{.glint{{animation:slide 5s ease-in-out infinite}}}}
</style>
<defs><clipPath id="bar"><rect x="4" y="6" width="592" height="10" rx="5"/></clipPath>
<linearGradient id="light"><stop stop-color="white" stop-opacity="0"/><stop offset=".5" stop-color="white" stop-opacity=".52"/><stop offset="1" stop-color="white" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#bar)">"""
x = 4
for i, (_, p) in enumerate(labels):
    width = 5.92 * p
    svg += f'<rect x="{x:.3f}" y="6" width="{width:.3f}" height="10" fill="{palette[i]}"/>'
    x += width
svg += '<rect class="glint" x="0" y="6" width="88" height="10" fill="url(#light)" transform="translate(-90 0)"/></g>'
for i, (name, p) in enumerate(labels):
    x, y = 10 + 200*(i%3), 39 + 29*(i//3)
    pct = f'{p:.1f}%' if p >= .05 else '&lt;0.1%'
    svg += f'<circle cx="{x}" cy="{y}" r="5" fill="{palette[i]}"/><text x="{x+12}" y="{y+5}">{name} {pct}</text>'
Path('usage.svg').write_text(svg + '</svg>\n', encoding='utf-8')
