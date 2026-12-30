import re
from datetime import date
from typing import NamedTuple

import feedparser
import requests

from gcp_release_notes import first_sentence, product_updates

FEED_URLS = {
    'aws': 'https://aws.amazon.com/about-aws/whats-new/recent/feed/',
    'azure': 'https://www.microsoft.com/releasecommunications/api/v2/azure/rss',
    'gcp': 'https://cloud.google.com/feeds/gcp-release-notes.xml',
    'oci': 'https://docs.oracle.com/en-us/iaas/releasenotes/feed',
    'cloudflare': 'https://developers.cloudflare.com/changelog/rss/index.xml',
    'alibaba': 'https://file-intl.alicdn.com/stmt/2/alibabacloud/notice/feed/1.0/en/rss',
    'akamai': 'https://techdocs.akamai.com/cloud-computing/changelog.rss',
    'digitalocean': 'https://docs.digitalocean.com/release-notes/index.xml',
}
TIMEOUT_SECONDS = 60
INVISIBLE_CHARACTERS = re.compile(r'[\u200b\u200e\u200f\u2060\ufeff]')
ALIBABA_MAINTENANCE = re.compile(
    r'network upgrade|architecture upgrade|upgrade notice|notice of .*upgrade|vulnerability notice', re.IGNORECASE
)
LEADING_DATE = re.compile(r'^[A-Z][a-z]+ \d{1,2}, \d{4}\W+')


class NewsItem(NamedTuple):
    day: str
    title: str
    link: str


def fetch_news(provider):
    response = requests.get(FEED_URLS[provider], timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return parse_feed(provider, response.content)


def parse_feed(provider, content):
    entries = feedparser.parse(content).entries
    items = [
        make_item(provider, day, title, entry.link)
        for entry in entries
        if (day := entry_day(entry))
        for title in entry_titles(provider, entry)
    ]
    if not items:
        raise ValueError('no news found in the feed')
    return items


def make_item(provider, day, title, link):
    if not link.startswith(('https://', 'http://')):
        raise ValueError('a news link is not a web address')
    if provider == 'aws':
        link = link.rstrip('/') + '/'
    return NewsItem(day, ' '.join(INVISIBLE_CHARACTERS.sub('', title).split()), link)


def entry_day(entry):
    published = entry.get('published_parsed') or entry.get('updated_parsed')
    return date(*published[:3]).isoformat() if published else None


def entry_titles(provider, entry):
    if provider == 'gcp':
        return product_updates(entry.content[0].value if entry.get('content') else entry.get('summary', ''))
    if provider == 'azure':
        return [re.sub(r'^\[[^\]]+\]\s*', '', entry.title.replace('\\', ''))]
    if provider == 'alibaba':
        return [] if ALIBABA_MAINTENANCE.search(entry.title) else [entry.title]
    if provider == 'akamai':
        return [LEADING_DATE.sub('', entry.title)]
    if provider == 'digitalocean':
        return [digitalocean_title(entry)]
    return [entry.title]


def digitalocean_title(entry):
    products = re.search(r'\((.+)\)$', entry.title)
    summary = first_sentence(re.split(r'\s+For more information', entry.get('summary', ''))[0])
    return f'{products[1]}: {summary}' if products and summary else entry.title
