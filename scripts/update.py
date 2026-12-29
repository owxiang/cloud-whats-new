import json
import sys
from pathlib import Path

from feeds import FEED_URLS, NewsItem, fetch_news
from pages import write_pages

ROOT = Path(__file__).resolve().parent.parent


def merge_items(saved, fetched):
    fetched_links = {item.link for item in fetched}
    kept = [item for item in saved if item.link not in fetched_links]
    by_title = sorted(fetched + kept, key=lambda item: item.title)
    return sorted(by_title, key=lambda item: item.day, reverse=True)


def data_file(provider):
    return ROOT / 'site' / 'data' / f'{provider}.json'


def read_items(provider):
    path = data_file(provider)
    if not path.exists():
        return []
    return [NewsItem(*row) for row in json.loads(path.read_text(encoding='utf-8'))]


def save_items(provider, items):
    path = data_file(provider)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = ',\n'.join(json.dumps(item, ensure_ascii=False) for item in items)
    path.write_text(f'[\n{rows}\n]\n', encoding='utf-8')
    write_pages(ROOT, provider, items)


def update_provider(provider):
    saved = read_items(provider)
    merged = merge_items(saved, fetch_news(provider))
    save_items(provider, merged)
    print(f'{provider}: {len(merged) - len(saved)} new items, {len(merged)} in total')


def main():
    failed = []
    for provider in FEED_URLS:
        try:
            update_provider(provider)
        except Exception as error:
            print(f'{provider} failed: {error}', file=sys.stderr)
            failed.append(provider)
    if failed:
        sys.exit(f'Failed providers: {", ".join(failed)}')


if __name__ == '__main__':
    main()
