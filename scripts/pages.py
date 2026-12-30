import re
from datetime import date
from itertools import groupby

PROVIDER_NAMES = {
    'aws': 'AWS',
    'azure': 'Azure',
    'gcp': 'GCP',
    'oci': 'OCI',
    'cloudflare': 'Cloudflare',
    'alibaba': 'Alibaba',
    'akamai': 'Akamai',
    'digitalocean': 'DigitalOcean',
}
SEARCH_URL = 'https://owxiang.github.io/cloud-whats-new/'


def write_pages(root, provider, items):
    archive = root / 'archive' / provider
    archive.mkdir(parents=True, exist_ok=True)
    months = [(month, list(month_items)) for month, month_items in groupby(items, lambda item: item.day[:7])]
    for month, month_items in months:
        write_page(archive / f'{month}.md', month_page(provider, month, month_items))
    write_page(archive / 'README.md', archive_index(provider, [month for month, _ in months]))

    latest = root / 'news' / f'{provider}.md'
    latest.parent.mkdir(exist_ok=True)
    write_page(latest, latest_page(provider, items))


def write_page(path, blocks):
    path.write_text('\n\n'.join(blocks) + '\n', encoding='utf-8')


def latest_page(provider, items):
    latest_day = items[0].day
    return [
        f'# {PROVIDER_NAMES[provider]} - {format_day(latest_day)}',
        f'[Past news](../archive/{provider}/README.md) | [Search]({SEARCH_URL}?provider={provider})',
        link_list(item for item in items if item.day == latest_day),
    ]


def month_page(provider, month, items):
    blocks = [f'# {PROVIDER_NAMES[provider]} - {first_of(month):%B %Y}', '[All months](README.md)']
    for day, day_items in groupby(items, lambda item: item.day):
        blocks += [f'## {format_day(day)}', link_list(day_items)]
    return blocks


def archive_index(provider, months):
    blocks = [f'# {PROVIDER_NAMES[provider]} past news']
    for year, year_months in groupby(months, lambda month: month[:4]):
        links = [f'[{first_of(month):%b}]({month}.md)' for month in sorted(year_months)]
        blocks += [f'## {year}', ' | '.join(links)]
    return blocks


def link_list(items):
    return '\n'.join(f'- {markdown_link(item.title, item.link)}' for item in items)


def markdown_link(title, link):
    escaped_title = re.sub(r'([\\`*_\[\]<>~])', r'\\\1', title)
    escaped_link = link.replace('(', '%28').replace(')', '%29').replace(' ', '%20')
    return f'[{escaped_title}]({escaped_link})'


def first_of(month):
    return date.fromisoformat(f'{month}-01')


def format_day(day):
    parsed_day = date.fromisoformat(day)
    return f'{parsed_day.day} {parsed_day:%B %Y}'
