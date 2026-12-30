const PAGE_SIZE = 100;
const PROVIDER_NAMES = {
  aws: 'AWS',
  azure: 'Azure',
  gcp: 'GCP',
  oci: 'OCI',
  cloudflare: 'Cloudflare',
  alibaba: 'Alibaba',
  akamai: 'Akamai',
  digitalocean: 'DigitalOcean',
};
const queryInput = document.querySelector('#query');
const checkboxes = [...document.querySelectorAll('#providers input')];
const statusText = document.querySelector('#status');
const resultList = document.querySelector('#results');
const moreButton = document.querySelector('#more');

let news = [];
let matches = [];
let failedProviders = [];

function readUrl() {
  const params = new URLSearchParams(location.search);
  queryInput.value = params.get('q') ?? '';
  const providers = params.get('provider')?.split(',');
  for (const checkbox of checkboxes) checkbox.checked = !providers || providers.includes(checkbox.value);
}

function writeUrl(query, providers) {
  const params = new URLSearchParams();
  if (query) params.set('q', query);
  if (providers.length < checkboxes.length) params.set('provider', providers.join(','));
  history.replaceState(null, '', params.size ? `?${params}` : location.pathname);
}

function wordPattern(word) {
  const escapedWord = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`(?<![\\p{L}\\p{N}])${escapedWord}(?![\\p{L}\\p{N}])`, 'iu');
}

function showMore() {
  const start = resultList.children.length;
  for (const { provider, day, title, link } of matches.slice(start, start + PAGE_SIZE)) {
    const row = document.createElement('li');
    const time = document.createElement('time');
    const name = document.createElement('span');
    const anchor = document.createElement('a');
    time.textContent = day;
    name.textContent = PROVIDER_NAMES[provider];
    anchor.textContent = title;
    anchor.href = link;
    row.append(time, name, anchor);
    resultList.append(row);
  }
  moreButton.hidden = resultList.children.length >= matches.length;
}

function search() {
  const query = queryInput.value.trim();
  const providers = checkboxes.filter(checkbox => checkbox.checked).map(checkbox => checkbox.value);
  const patterns = query.split(/\s+/).filter(Boolean).map(wordPattern);
  matches = news.filter(({ provider, title }) => providers.includes(provider) && patterns.every(pattern => pattern.test(title)));
  const count = `${matches.length.toLocaleString('en')} ${matches.length === 1 ? 'result' : 'results'}, newest first.`;
  const warning = failedProviders.length ? ` Could not load ${failedProviders.join(', ')}. Reload to try again.` : '';
  statusText.textContent = count + warning;
  resultList.replaceChildren();
  showMore();
  writeUrl(query, providers);
}

async function loadProvider(provider) {
  const response = await fetch(`data/${provider}.json`);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const items = await response.json();
  return items.map(([day, title, link]) => ({ provider, day, title, link }));
}

readUrl();
document.querySelector('form').addEventListener('submit', event => event.preventDefault());
moreButton.addEventListener('click', showMore);

const providerKeys = Object.keys(PROVIDER_NAMES);
const loads = await Promise.allSettled(providerKeys.map(loadProvider));
news = loads.flatMap(load => load.value ?? []).sort((first, second) => second.day.localeCompare(first.day));
failedProviders = providerKeys.filter((_, index) => loads[index].status === 'rejected').map(provider => PROVIDER_NAMES[provider]);
document.querySelector('form').addEventListener('input', search);
search();
