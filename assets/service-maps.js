const companyMap = document.querySelector('.company-map-toggle');

if (companyMap) {
  companyMap.addEventListener('toggle', () => {
    if (!companyMap.open || companyMap.querySelector('iframe')) return;

    const frame = document.createElement('iframe');
    frame.className = 'location-map';
    frame.title = 'خريطة موقع شركة النهرين';
    frame.width = '600';
    frame.height = '450';
    frame.allowFullscreen = true;
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    frame.src = 'https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d462423.1511749206!2d55.646628951378155!3d25.112662031109522!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3e5f4300088919d1%3A0xc6f4e93c06cd809f!2sAl%20Nahrayn%20Compony!5e0!3m2!1sar!2sae!4v1796078261945!5m2!1sar!2sae';
    companyMap.append(frame);
  });
  companyMap.hidden = false;
}
