import re
from datetime import date
from typing import NamedTuple

import feedparser
import requests

from gcp_release_notes import product_updates

FEED_URLS = {
    'aws': 'https://aws.amazon.com/about-aws/whats-new/recent/feed/',
    'azure': 'https://www.microsoft.com/releasecommunications/api/v2/azure/rss',
    'gcp': 'https://cloud.google.com/feeds/gcp-release-notes.xml',
    'oci': 'https://docs.oracle.com/en-us/iaas/releasenotes/feed',
    'cloudflare': 'https://developers.cloudflare.com/changelog/rss/index.xml',
}
TIMEOUT_SECONDS = 60
INVISIBLE_CHARACTERS = re.compile(r'[\u200b\u200e\u200f\u2060\ufeff]')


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
    return [entry.title]
