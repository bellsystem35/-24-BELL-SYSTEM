(() => {
  'use strict';

  const section = document.querySelector('[data-service-request]');
  if (!section) return;

  const services = [
    { id: 'drain-unblocking', label: 'تسليك المجاري', group: 'الصرف الصحي', hint: 'اذكر نقاط الصرف المتأثرة، وهل يوجد بطء أو رجوع مياه.' },
    { id: 'drain-cleaning', label: 'تنظيف البالوعات', group: 'الصرف الصحي', hint: 'اذكر مكان البالوعة وما لاحظته من رواسب أو بطء أو رائحة.' },
    { id: 'sewer-suction', label: 'شفط المجاري والبيارات', group: 'الصرف الصحي', hint: 'اذكر موضع الامتلاء أو الطفح وإمكانية وصول سيارة الشفط.' },
    { id: 'sewer-odor-treatment', label: 'معالجة روائح المجاري', group: 'الصرف الصحي', hint: 'اذكر مصدر الرائحة ومتى تظهر، وهل تتأثر أكثر من نقطة.' },
    { id: 'sewer-maintenance', label: 'صيانة مجاري الصرف الصحي', group: 'الصرف الصحي', hint: 'اذكر العطل ومدة تكراره وأي إصلاح سابق.' },
    { id: 'sewer-emergency', label: 'طوارئ الصرف الصحي', group: 'الصرف الصحي', hint: 'اذكر مكان الطفح أو رجوع المياه وعدد نقاط الصرف المتأثرة.' },
    { id: 'cockroach-control', label: 'مكافحة الصراصير', group: 'مكافحة الآفات', hint: 'اذكر مكان ظهور الصراصير وتكرار مشاهدتها.' },
    { id: 'termite-control', label: 'مكافحة النمل الأبيض والرمة', group: 'مكافحة الآفات', hint: 'اذكر مواضع الآثار وحالة المبنى: قبل البناء أو بعده.' },
    { id: 'rodent-control', label: 'مكافحة الفئران والقوارض', group: 'مكافحة الآفات', hint: 'اذكر مكان ظهور الآثار ونقاط الدخول التي لاحظتها.' },
    { id: 'pigeon-control', label: 'مكافحة الحمام والطيور', group: 'مكافحة الآفات', hint: 'اذكر المكان المراد حمايته: بلكونة أو سطح أو مكيفات.' },
    { id: 'insulation-waterproofing', label: 'العزل المائي', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر موضع التسرب ومتى يظهر.' },
    { id: 'insulation-thermal', label: 'العزل الحراري', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر الغرفة أو السطح الذي ترتفع حرارته.' },
    { id: 'insulation-roofs', label: 'عزل الأسطح', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'صف حالة السطح وما لاحظته بعد المطر.' },
    { id: 'insulation-tanks', label: 'عزل الخزانات', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر موقع الخزان ومكان ظهور الرطوبة.' },
    { id: 'insulation-bathrooms', label: 'عزل الحمامات', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر موضع البلل ومتى يظهر.' },
    { id: 'insulation-warehouses', label: 'عزل الهناجر والمستودعات', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر نوع السقف وموضع الحرارة أو التكثف.' },
    { id: 'insulation-foam', label: 'العزل بالفوم', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر نوع السطح المراد عزله وحالته.' },
    { id: 'insulation-polyurethane', label: 'عزل البولي يوريثان', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر موضع التطبيق المطلوب وحالة السطح.' },
    { id: 'insulation-soundproofing', label: 'العزل الصوتي', group: 'العزل في الشارقة', sharjahOnly: true, hint: 'اذكر مصدر الصوت والغرفة المتأثرة.' }
  ];
  const fixedService = services.find(service => service.id === section.dataset.defaultService);
  const cities = { sharjah: 'الشارقة', dubai: 'دبي' };
  const form = document.createElement('form');
  form.className = 'request-form';
  form.setAttribute('aria-label', 'تجهيز طلب الخدمة عبر واتساب');
  // Controls intentionally have no names: no native GET submission can expose their values.
  // The form is mounted only after its submit handler has been attached.
  form.innerHTML = `
    <div class="request-fields">
      <div class="request-field">
        <label for="request-service">الخدمة المطلوبة</label>
        <select id="request-service" required><option value="">اختر الخدمة</option></select>
      </div>
      <div class="request-field">
        <label for="request-city">الإمارة</label>
        <select id="request-city" required aria-describedby="request-city-note">
          <option value="">اختر الإمارة</option>
          <option value="sharjah">الشارقة</option>
          <option value="dubai">دبي</option>
        </select>
        <p class="request-help" id="request-city-note" aria-live="polite"></p>
      </div>
      <div class="request-field">
        <label for="request-area">المنطقة أو الحي</label>
        <input id="request-area" type="text" required minlength="2" maxlength="80" autocomplete="address-level3" placeholder="مثال: التعاون أو القصيص">
      </div>
      <div class="request-field">
        <label for="request-property">نوع العقار</label>
        <select id="request-property" required>
          <option value="">اختر نوع العقار</option>
          <option>شقة</option><option>فيلا أو منزل</option><option>مبنى سكني</option>
          <option>مطعم أو مقهى</option><option>محل أو مكتب</option>
          <option>مستودع أو منشأة</option><option>عقار آخر</option>
        </select>
      </div>
      <div class="request-field request-wide">
        <label for="request-details">تفاصيل المشكلة <span class="request-optional">(اختياري)</span></label>
        <textarea id="request-details" rows="3" maxlength="600" aria-describedby="request-details-help"></textarea>
        <p class="request-help" id="request-details-help">أضف التفاصيل التي تساعد الفريق على فهم الطلب.</p>
      </div>
    </div>
    <div class="request-review-action">
      <button class="request-button" type="submit">مراجعة رسالة الطلب</button>
      <p class="request-help">ستراجع التفاصيل قبل فتح واتساب.</p>
    </div>
    <div class="request-preview" hidden>
      <h3 id="request-preview-title" tabindex="-1">راجع رسالتك</h3>
      <p class="request-message"></p>
      <p class="request-help">عند فتح واتساب تنتقل هذه التفاصيل إليه كمسودة؛ أرسلها بنفسك لإتمام الطلب.</p>
      <div class="request-preview-actions">
        <a class="request-button request-whatsapp" target="_blank" rel="noopener noreferrer">فتح الطلب في واتساب</a>
        <button class="request-edit" type="button">تعديل التفاصيل</button>
      </div>
    </div>
    <p class="request-status" role="status" aria-live="polite"></p>
  `;

  const serviceSelect = form.querySelector('#request-service');
  const citySelect = form.querySelector('#request-city');
  const area = form.querySelector('#request-area');
  const property = form.querySelector('#request-property');
  const details = form.querySelector('#request-details');
  const cityNote = form.querySelector('#request-city-note');
  const detailsHelp = form.querySelector('#request-details-help');
  const preview = form.querySelector('.request-preview');
  const previewTitle = form.querySelector('#request-preview-title');
  const message = form.querySelector('.request-message');
  const whatsapp = form.querySelector('.request-whatsapp');
  const status = form.querySelector('.request-status');
  const dubaiOption = citySelect.querySelector('[value="dubai"]');

  if (fixedService) {
    serviceSelect.replaceChildren(new Option(fixedService.label, fixedService.id, true, true));
    serviceSelect.setAttribute('aria-describedby', 'request-fixed-service');
    const serviceHint = document.createElement('p');
    serviceHint.id = 'request-fixed-service';
    serviceHint.className = 'request-help';
    serviceHint.textContent = 'خدمة هذا الدليل. لتغييرها افتح مركز جميع الخدمات.';
    serviceSelect.after(serviceHint);
  } else {
    for (const groupName of ['الصرف الصحي', 'مكافحة الآفات', 'العزل في الشارقة']) {
      const group = document.createElement('optgroup');
      group.label = groupName;
      services.filter(service => service.group === groupName).forEach(service => {
        group.append(new Option(service.label, service.id));
      });
      serviceSelect.append(group);
    }
  }

  const selectedService = () => services.find(service => service.id === serviceSelect.value);

  function invalidatePreview() {
    if (!preview.hidden) status.textContent = 'تغيّرت التفاصيل. راجع الرسالة مرة أخرى قبل فتح واتساب.';
    preview.hidden = true;
    whatsapp.removeAttribute('href');
  }

  function syncService() {
    const service = selectedService();
    const sharjahOnly = Boolean(service && service.sharjahOnly);
    dubaiOption.disabled = sharjahOnly;
    dubaiOption.hidden = sharjahOnly;
    if (sharjahOnly) citySelect.value = 'sharjah';
    cityNote.textContent = sharjahOnly ? 'هذه الخدمة متاحة في الشارقة فقط.' : '';
    detailsHelp.textContent = service ? service.hint : 'أضف التفاصيل التي تساعد الفريق على فهم الطلب.';
    invalidatePreview();
  }

  function selectCity(city, notify) {
    if (!cities[city]) return;
    if (selectedService()?.sharjahOnly) city = 'sharjah';
    if (citySelect.value !== city) {
      citySelect.value = city;
      invalidatePreview();
    }
    if (notify) document.dispatchEvent(new CustomEvent('service-city-select', { detail: { city } }));
  }

  form.addEventListener('input', () => {
    area.setCustomValidity('');
    invalidatePreview();
  });
  serviceSelect.addEventListener('change', syncService);
  citySelect.addEventListener('change', () => {
    invalidatePreview();
    selectCity(citySelect.value, true);
  });
  document.addEventListener('service-city-change', event => selectCity(event.detail?.city, false));

  form.addEventListener('submit', event => {
    event.preventDefault();
    invalidatePreview();
    area.setCustomValidity(area.value.trim().length < 2 ? 'اكتب اسم المنطقة أو الحي.' : '');
    if (!form.reportValidity()) return;
    const service = selectedService();
    if (!service || !cities[citySelect.value]) return;
    if (service.sharjahOnly && citySelect.value !== 'sharjah') {
      syncService();
      status.textContent = 'العزل متاح في الشارقة فقط. راجع الإمارة وأعد تجهيز الرسالة.';
      citySelect.focus();
      return;
    }
    const lines = [
      `السلام عليكم، أود طلب خدمة ${service.label} في ${cities[citySelect.value]}.`,
      `المنطقة: ${area.value.trim()}`,
      `نوع العقار: ${property.value}`
    ];
    if (details.value.trim()) lines.push(`تفاصيل المشكلة: ${details.value.trim()}`);
    const draft = lines.join('\n');
    message.textContent = draft;
    whatsapp.href = `https://wa.me/971559550350?text=${encodeURIComponent(draft)}`;
    preview.hidden = false;
    status.textContent = 'الرسالة جاهزة للمراجعة. لم يُرسل الطلب إلى الشركة.';
    previewTitle.focus();
  });
  form.querySelector('.request-edit').addEventListener('click', () => {
    invalidatePreview();
    area.focus();
  });

  // Navigation links remain ordinary anchors when JavaScript is unavailable.
  document.querySelectorAll('a[data-request-city], a[data-request-service]').forEach(link => {
    link.addEventListener('click', () => {
      const service = services.find(item => item.id === link.dataset.requestService);
      if (service && !fixedService) {
        serviceSelect.value = service.id;
        syncService();
      }
      if (link.dataset.requestCity) selectCity(link.dataset.requestCity, true);
      const firstField = serviceSelect.value ? (citySelect.value ? area : citySelect) : serviceSelect;
      firstField.focus({ preventScroll: true });
    });
  });

  const initialCity = document.documentElement.dataset.serviceCity ||
    (window.location.hash === '#dubai' ? 'dubai' : fixedService ? 'sharjah' : '');
  selectCity(initialCity, false);
  syncService();
  section.querySelector('[data-request-form]').append(form);
})();
