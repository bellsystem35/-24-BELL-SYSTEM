(() => {
  const cityLinks = {
    sharjah: document.getElementById('whatsapp-sharjah'),
    dubai: document.getElementById('whatsapp-dubai'),
  };

  // The directory has no fixed city links; leave its independent controls alone.
  if (!cityLinks.sharjah || !cityLinks.dubai) return;

  const generalLinks = [...document.querySelectorAll(
    '.hero a[href^="https://wa.me/"], .floating a[href^="https://wa.me/"], #quick-whatsapp, [data-city-whatsapp]'
  )].filter(link => link.tagName === 'A' && !Object.values(cityLinks).includes(link));
  let selectedCity;

  function selectCity(city) {
    if (!Object.hasOwn(cityLinks, city) || city === selectedCity) return;

    selectedCity = city;
    const label = city === 'dubai' ? 'واتساب دبي' : 'واتساب الشارقة';
    generalLinks.forEach(link => {
      link.href = cityLinks[city].href;
      link.textContent = label;
      if (link.hasAttribute('aria-label')) link.setAttribute('aria-label', label);
    });
    document.documentElement.dataset.serviceCity = city;
    document.dispatchEvent(new CustomEvent('service-city-change', { detail: { city } }));
  }

  function selectCityFromUrl() {
    const section = window.location.hash;
    const queryCity = new URL(window.location.href).searchParams.get('city');
    if (section === '#dubai') {
      selectCity('dubai');
    } else if (['#sharjah', '#start', '#areas'].includes(section)) {
      selectCity('sharjah');
    } else {
      selectCity(Object.hasOwn(cityLinks, queryCity) ? queryCity : 'sharjah');
    }
  }

  document.addEventListener('service-city-select', event => {
    selectCity(event.detail?.city);
  });
  window.addEventListener('hashchange', selectCityFromUrl);
  window.addEventListener('popstate', selectCityFromUrl);
  window.addEventListener('pageshow', selectCityFromUrl);
  selectCityFromUrl();
})();
