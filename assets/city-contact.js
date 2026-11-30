const quickWhatsApp = document.getElementById('quick-whatsapp');
const sharjahWhatsApp = document.getElementById('whatsapp-sharjah');
const dubaiWhatsApp = document.getElementById('whatsapp-dubai');

if (quickWhatsApp && sharjahWhatsApp && dubaiWhatsApp) {
  const defaultUrl = quickWhatsApp.href;
  const defaultLabel = quickWhatsApp.textContent;

  function updateQuickContact() {
    const section = window.location.hash;
    if (section === '#dubai') {
      quickWhatsApp.href = dubaiWhatsApp.href;
      quickWhatsApp.textContent = 'واتساب دبي';
    } else if (['#sharjah', '#start', '#areas'].includes(section)) {
      quickWhatsApp.href = sharjahWhatsApp.href;
      quickWhatsApp.textContent = 'واتساب الشارقة';
    } else if (!section) {
      quickWhatsApp.href = defaultUrl;
      quickWhatsApp.textContent = defaultLabel;
    }
  }

  updateQuickContact();
  window.addEventListener('hashchange', updateQuickContact);
}
