import unittest

from feeds import NewsItem, make_item, parse_feed
from gcp_release_notes import first_sentence
from pages import markdown_link
from update import merge_items


def rss(title, link, description=''):
    return (
        '<rss version="2.0"><channel><item>'
        f'<title>{title}</title><link>{link}</link>'
        f'<description>{description}</description>'
        '<pubDate>Mon, 28 Dec 2026 23:30:00 GMT</pubDate>'
        '</item></channel></rss>'
    ).encode()


class UpdateTest(unittest.TestCase):
    def test_merge_keeps_old_items_and_replaces_changed_ones(self):
        saved = [NewsItem('2026-12-02', 'Old title', 'https://a/1'), NewsItem('2026-12-01', 'Kept', 'https://a/2')]
        fetched = [NewsItem('2026-12-02', 'New title', 'https://a/1'), NewsItem('2026-12-03', 'Added', 'https://a/3')]
        merged = merge_items(saved, fetched)
        self.assertEqual([item[1] for item in merged], ['Added', 'New title', 'Kept'])
        self.assertEqual(merge_items(merged, fetched), merged)

    def test_merge_keeps_every_product_that_shares_a_link(self):
        fetched = [
            NewsItem('2026-12-02', 'Product A', 'https://a/1'),
            NewsItem('2026-12-02', 'Product B', 'https://a/1'),
        ]
        self.assertEqual(merge_items(fetched, fetched), fetched)

    def test_feed_items_are_normalised(self):
        self.assertEqual(
            parse_feed('aws', rss('\ufeffS3   news', 'https://aws.amazon.com/new')),
            [NewsItem('2026-12-28', 'S3 news', 'https://aws.amazon.com/new/')],
        )
        self.assertEqual(parse_feed('azure', rss('[Launched] News', 'https://a/1'))[0][1], 'News')

    def test_alibaba_maintenance_is_dropped(self):
        feature = '[Upgrade] Certificate Management Service Now Supports Automatic Hosting'
        self.assertEqual(parse_feed('alibaba', rss(feature, 'https://a/1'))[0].title, feature)
        for title in (
            '[Network Upgrade] Upgrades on Dec. 30, 2026(Supplement)',
            '[Upgrade] Notice of Router upgrade in the Korea',
            '[Upgrade] DataHub Saudi Arabia Public Cloud Architecture Upgrade',
            'ApsaraMQ for MQTT January 2027 Upgrade Notice',
            '[Vulnerability Notice] Node.js Memory Corruption',
        ):
            with self.subTest(title), self.assertRaises(ValueError):
                parse_feed('alibaba', rss(title, 'https://a/1'))

    def test_akamai_date_is_removed(self):
        items = parse_feed('akamai', rss('Dec 8, 2026 \u2014 Expanded firewall support', 'https://a/1'))
        self.assertEqual(items[0].title, 'Expanded firewall support')

    def test_digitalocean_title_comes_from_the_summary(self):
        def title(description):
            return parse_feed('digitalocean', rss('28 December 2026 (droplets, api)', 'https://a/1', description))[0].title

        self.assertEqual(
            title('This model is now available:\nBeam For more information, see the Models page.'),
            'droplets, api: This model is now available: Beam.',
        )
        self.assertEqual(title('Fedora 43 has reached end of life. More text.'), 'droplets, api: Fedora 43 has reached end of life.')
        self.assertEqual(title(''), '28 December 2026 (droplets, api)')

    def test_bad_feeds_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_feed('aws', b'<html>error</html>')
        with self.assertRaises(ValueError):
            parse_feed('gcp', rss('28 December 2026', 'https://a/1'))
        with self.assertRaises(ValueError):
            make_item('aws', '2026-12-28', 'News', 'javascript:alert(1)')

    def test_gcp_entry_is_split_by_update(self):
        content = (
            '<feed xmlns="http://www.w3.org/2005/Atom"><entry><updated>2026-12-28T00:00:00-08:00</updated>'
            '<link href="https://a/1"/><content type="html"><![CDATA['
            '<h2 class="release-note-product-title">BigQuery</h2><h3>Feature</h3><p>Rows &amp; columns are now faster.</p>'
            '<h3>Fixed</h3><p>Exports no longer fail at night.</p>'
            '<h2 class="release-note-product-title">Cloud Run</h2><h3>Issue</h3><p>This section is not relevant here.</p>'
            ']]></content></entry></feed>'
        ).encode()
        self.assertEqual(
            parse_feed('gcp', content),
            [
                NewsItem('2026-12-28', 'BigQuery: Rows & columns are now faster.', 'https://a/1'),
                NewsItem('2026-12-28', 'BigQuery: Exports no longer fail at night.', 'https://a/1'),
            ],
        )

    def test_gcp_sentences(self):
        self.assertEqual(
            first_sentence('<p>Node.js 26.x fixes many vulnerabilities. More text.</p>'),
            'Node.js 26.x fixes many vulnerabilities.',
        )
        self.assertIsNone(first_sentence('For more information, see the support page.'))
        self.assertTrue(first_sentence('vulnerabilities ' * 30).endswith('vulnerabilities...'))

    def test_markdown_is_escaped(self):
        self.assertEqual(markdown_link('[x] a_b', 'https://a/(1)'), r'[\[x\] a\_b](https://a/%281%29)')


if __name__ == '__main__':
    unittest.main()
