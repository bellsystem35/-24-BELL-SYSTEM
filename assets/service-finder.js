(() => {
  'use strict';

  const finder = document.querySelector('#service-finder[data-service-finder]');
  if (!finder) return;

  const form = finder.querySelector('#finder-form');
  const query = finder.querySelector('#finder-query');
  const city = finder.querySelector('#finder-city');
  const category = finder.querySelector('#finder-category');
  const reset = finder.querySelector('#finder-reset');
  const status = finder.querySelector('#finder-status');
  const empty = finder.querySelector('#finder-empty');
  const emptyMessage = finder.querySelector('#finder-empty-message');
  const navigationLinks = [...document.querySelectorAll('a[data-finder-link]')];
  const groups = [...document.querySelectorAll('[data-finder-group]')];
  const cards = [...document.querySelectorAll('[data-finder-card]')];
  const categories = new Set(['drainage', 'pest', 'insulation']);
  const cityLabels = { sharjah: 'الشارقة', dubai: 'دبي' };

  // Incomplete markup leaves the original full catalogue and hidden search controls intact.
  if (!form || form.tagName !== 'FORM' || !query || query.tagName !== 'INPUT' ||
      !city || city.tagName !== 'SELECT' || !category || category.tagName !== 'SELECT' ||
      !reset || reset.tagName !== 'BUTTON' || !status || !empty || !emptyMessage ||
      !form.contains(query) || !form.contains(city) || !form.contains(category) ||
      !empty.contains(emptyMessage) || !navigationLinks.length || !cards.length ||
      groups.length !== categories.size ||
      new Set(groups.map(group => group.dataset.finderGroup)).size !== categories.size ||
      groups.some(group => !categories.has(group.dataset.finderGroup) || !group.querySelector('h2')) ||
      groups.some(group => [...group.querySelectorAll('.directory-card')]
        .some(card => !card.hasAttribute('data-finder-card')))) return;

  function normalize(text) {
    return String(text || '').normalize('NFKC').toLowerCase()
      .replace(/[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]/g, '')
      .replace(/\u0640/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ؤ/g, 'و')
      .replace(/[ئى]/g, 'ي')
      .replace(/ة/g, 'ه')
      .replace(/[^\p{L}\p{N}\s]/gu, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  const entries = cards.map(card => {
    const group = card.closest('[data-finder-group]');
    const title = card.querySelector('h3');
    const description = card.querySelector('p');
    const cities = [...new Set((card.dataset.cities || '').split(/\s+/).filter(Boolean))];
    const cityLinks = [...card.querySelectorAll('a[data-finder-city]')];
    if (!groups.includes(group) || !title || !description || !card.dataset.serviceId ||
        !cities.length || cities.some(value => !Object.hasOwn(cityLabels, value)) ||
        (group.dataset.finderGroup === 'insulation' && (cities.length !== 1 || cities[0] !== 'sharjah')) ||
        cityLinks.some(link => !cities.includes(link.dataset.finderCity))) return null;
    return {
      card,
      group,
      cities,
      cityLinks,
      category: group.dataset.finderGroup,
      search: normalize([
        title.textContent,
        description.textContent,
        card.dataset.searchTerms,
        group.querySelector('h2').textContent,
        ...cities.map(value => 'في ' + cityLabels[value]),
      ].join(' ')),
    };
  });
  if (entries.some(entry => !entry) ||
      new Set(cards.map(card => card.dataset.serviceId)).size !== cards.length ||
      groups.some(group => !entries.some(entry => entry.group === group))) return;

  const catalogTargets = new Set([...groups, ...cards]);

  function render() {
    const selectedCity = Object.hasOwn(cityLabels, city.value) ? city.value : '';
    const selectedCategory = categories.has(category.value) ? category.value : '';
    const words = normalize(query.value).split(' ').filter(Boolean);
    let count = 0;
    const visibleGroups = new Set();

    entries.forEach(entry => {
      const matches = (!selectedCity || entry.cities.includes(selectedCity)) &&
        (!selectedCategory || entry.category === selectedCategory) &&
        words.every(word => entry.search.includes(word));
      entry.card.hidden = !matches;
      entry.cityLinks.forEach(link => {
        link.hidden = Boolean(selectedCity && link.dataset.finderCity !== selectedCity);
      });
      if (matches) {
        count += 1;
        visibleGroups.add(entry.group);
      }
    });
    groups.forEach(group => { group.hidden = !visibleGroups.has(group); });

    const summary = 'عدد الخدمات المعروضة: ' + count + ' من ' + entries.length;
    if (status.textContent !== summary) status.textContent = summary;
    empty.hidden = count !== 0;
    emptyMessage.textContent = selectedCity === 'dubai' && selectedCategory === 'insulation'
      ? 'خدمات العزل متاحة في الشارقة فقط. اختر الشارقة لعرضها.'
      : 'غيّر كلمات البحث أو الإمارة أو الفئة، أو امسح عوامل البحث لإظهار جميع الخدمات.';
  }

  function clearFilters(focusQuery) {
    query.value = '';
    city.value = '';
    category.value = '';
    render();
    if (focusQuery) query.focus();
  }

  function targetFromHash(hash) {
    if (!hash) return null;
    let id;
    try {
      id = decodeURIComponent(hash.slice(1));
    } catch {
      return null;
    }
    const target = document.getElementById(id);
    return catalogTargets.has(target) ? target : null;
  }

  function revealTarget(target, scroll) {
    if (!target) return;
    const group = target.closest('[data-finder-group]');
    if (!target.hidden && !group?.hidden) return;
    clearFilters(false);
    if (scroll && typeof target.scrollIntoView === 'function') {
      target.scrollIntoView({ block: 'start' });
    }
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    render();
  });
  form.addEventListener('input', event => {
    if ([query, city, category].includes(event.target)) render();
  });
  form.addEventListener('change', event => {
    if ([query, city, category].includes(event.target)) render();
  });
  reset.addEventListener('click', () => clearFilters(true));

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
        event.shiftKey || event.altKey || !(event.target instanceof Element)) return;
    const link = event.target.closest('a[href]');
    if (!link || link.hasAttribute('download') ||
        (link.target && link.target.toLowerCase() !== '_self')) return;
    const url = new URL(link.href, window.location.href);
    if (url.origin !== window.location.origin || url.pathname !== window.location.pathname ||
        url.search !== window.location.search) return;
    // Reveal before native fragment navigation, including a click on the current fragment.
    // No request fields, links or history entries are changed by the finder.
    revealTarget(targetFromHash(url.hash), false);
  });

  window.addEventListener('hashchange', () => {
    revealTarget(targetFromHash(window.location.hash), true);
  });
  window.addEventListener('pageshow', () => {
    render();
    revealTarget(targetFromHash(window.location.hash), true);
  });

  render();
  finder.hidden = false;
  navigationLinks.forEach(link => { link.hidden = false; });
  revealTarget(targetFromHash(window.location.hash), true);
})();
