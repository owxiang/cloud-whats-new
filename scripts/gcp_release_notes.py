import html
import re
import textwrap

RELEVANT_SECTIONS = {'feature', 'announcement', 'fixed', 'security', 'libraries'}
INCOMPLETE_ENDINGS = (':', 'The following', 'in the following', 'contains the following')
MIN_SENTENCE_LENGTH = 15
MAX_SENTENCE_LENGTH = 200

HTML_FLAGS = re.DOTALL | re.IGNORECASE
PRODUCT_HEADING = re.compile(r'<h2[^>]*class="[^"]*release-note-product-title[^"]*"[^>]*>(.*?)</h2>', HTML_FLAGS)
SECTION_HEADING = re.compile(r'<h3[^>]*>(.*?)</h3>', HTML_FLAGS)
PARAGRAPH = re.compile(r'<p[^>]*>(.*?)</p>', HTML_FLAGS)
FIRST_SENTENCE = re.compile(r'.*?[.!?](?=\s+[A-Z]|$)')


def plain_text(markup):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', '', markup)).split())


def split_by_heading(heading, markup):
    parts = heading.split(markup)
    return [(plain_text(title), body) for title, body in zip(parts[1::2], parts[2::2])]


def first_sentence(paragraph):
    text = plain_text(paragraph)
    match = FIRST_SENTENCE.match(text)
    sentence = (match.group() if match else text).rstrip('.!? ')
    if len(sentence) < MIN_SENTENCE_LENGTH:
        return None
    if sentence.startswith('For more information') or sentence.endswith(INCOMPLETE_ENDINGS):
        return None
    return textwrap.shorten(f'{sentence}.', MAX_SENTENCE_LENGTH, placeholder='...')


def section_summary(section):
    sentences = map(first_sentence, PARAGRAPH.findall(section))
    return next(filter(None, sentences), None)


def product_updates(markup):
    updates = [
        f'{product}: {summary}'
        for product, product_body in split_by_heading(PRODUCT_HEADING, markup)
        for section_name, section in split_by_heading(SECTION_HEADING, product_body)
        if section_name.lower() in RELEVANT_SECTIONS and (summary := section_summary(section))
    ]
    return list(dict.fromkeys(updates))
