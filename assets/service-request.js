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
  form.noValidate = true;
  // Controls intentionally have no names: no native GET submission can expose their values.
  // The form is mounted only after its submit handler has been attached.
  form.innerHTML = `
    <p class="request-requirements">الخدمة والإمارة والمنطقة ونوع العقار مطلوبة. تفاصيل المشكلة اختيارية.</p>
    <div class="request-fields">
      <div class="request-field">
        <label for="request-service">الخدمة المطلوبة</label>
        <select id="request-service" required aria-describedby="request-service-error"><option value="">اختر الخدمة</option></select>
        <p class="request-error" id="request-service-error" hidden></p>
      </div>
      <div class="request-field">
        <label for="request-city">الإمارة</label>
        <select id="request-city" required aria-describedby="request-city-note request-city-error">
          <option value="">اختر الإمارة</option>
          <option value="sharjah">الشارقة</option>
          <option value="dubai">دبي</option>
        </select>
        <p class="request-help" id="request-city-note" aria-live="polite"></p>
        <p class="request-error" id="request-city-error" hidden></p>
      </div>
      <div class="request-field">
        <label for="request-area">المنطقة أو الحي</label>
        <input id="request-area" type="text" required minlength="2" maxlength="80" autocomplete="address-level3" aria-describedby="request-area-help request-area-error" placeholder="مثال: التعاون أو القصيص">
        <p class="request-help" id="request-area-help">من حرفين إلى 80 حرفًا.</p>
        <p class="request-error" id="request-area-error" hidden></p>
      </div>
      <div class="request-field">
        <label for="request-property">نوع العقار</label>
        <select id="request-property" required aria-describedby="request-property-error">
          <option value="">اختر نوع العقار</option>
          <option>شقة</option><option>فيلا أو منزل</option><option>مبنى سكني</option>
          <option>مطعم أو مقهى</option><option>محل أو مكتب</option>
          <option>مستودع أو منشأة</option><option>عقار آخر</option>
        </select>
        <p class="request-error" id="request-property-error" hidden></p>
      </div>
      <div class="request-field request-wide">
        <label for="request-details">تفاصيل المشكلة <span class="request-optional">(اختياري)</span></label>
        <textarea id="request-details" rows="3" maxlength="600" aria-describedby="request-details-help request-details-limit request-details-error"></textarea>
        <p class="request-help" id="request-details-help">أضف التفاصيل التي تساعد الفريق على فهم الطلب.</p>
        <p class="request-help" id="request-details-limit">يمكنك كتابة حتى 600 حرف.</p>
        <p class="request-error" id="request-details-error" hidden></p>
      </div>
    </div>
    <div class="request-review-action">
      <button class="request-button" type="submit">مراجعة رسالة الطلب</button>
      <p class="request-help">ستراجع التفاصيل قبل اختيار جهة التواصل المناسبة للإمارة.</p>
    </div>
    <div class="request-preview" hidden>
      <h3 id="request-preview-title" tabindex="-1">راجع رسالتك</h3>
      <p class="request-message"></p>
      <p class="request-help request-preview-note">في الشارقة تُفتح الرسالة في واتساب كمسودة. في دبي تُعرض صفحة شركة النهرين؛ يمكنك نسخ تفاصيل الطلب من المعاينة.</p>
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
  const fields = [serviceSelect, citySelect, area, property, details];
  const fieldErrors = new Map(fields.map(field => [field, form.querySelector(`#${field.id}-error`)]));
  const allowedProperties = new Set([...property.options].filter(option => option.value && !option.disabled).map(option => option.value));
  let validationAttempted = false;
  let showingValidationStatus = false;

  if (fixedService) {
    serviceSelect.replaceChildren(new Option(fixedService.label, fixedService.id, true, true));
    serviceSelect.setAttribute('aria-describedby', `request-fixed-service ${serviceSelect.getAttribute('aria-describedby')}`);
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
  const isCity = city => Object.hasOwn(cities, city);
  // Keep references before their hrefs are updated with the selected context.
  const requestLinks = [...document.querySelectorAll(
    'a[data-request-city], a[data-request-service], a[data-request-context], a[href="#request"]'
  )].filter(link => {
    const url = new URL(link.href, window.location.href);
    return url.origin === window.location.origin && url.pathname === window.location.pathname;
  });
  const directoryLinks = [];
  if (fixedService) {
    const scripts = [document.currentScript, ...document.querySelectorAll('script[src]')].filter(Boolean);
    for (const script of scripts) {
      if (!script.src) continue;
      let scriptUrl;
      try {
        scriptUrl = new URL(script.src, window.location.href);
      } catch {
        continue;
      }
      if (scriptUrl.origin !== window.location.origin || !scriptUrl.pathname.endsWith('/assets/service-request.js')) continue;
      const directoryUrl = new URL('../services/', scriptUrl);
      document.querySelectorAll('a[data-request-directory]').forEach(link => {
        let destination;
        try {
          destination = new URL(link.href, window.location.href);
        } catch {
          return;
        }
        if (destination.origin === directoryUrl.origin && destination.pathname === directoryUrl.pathname) {
          directoryLinks.push({ link, originalUrl: destination.href });
        }
      });
      break;
    }
  }

  function setStatus(text, isValidationStatus = false) {
    if (status.textContent !== text) status.textContent = text;
    showingValidationStatus = isValidationStatus;
  }

  function invalidatePreview() {
    if (!preview.hidden) setStatus('تغيّرت التفاصيل. راجع الطلب مرة أخرى قبل اختيار وسيلة التواصل.');
    preview.hidden = true;
    whatsapp.removeAttribute('href');
  }

  function validationMessage(field) {
    const service = selectedService();
    if (field === serviceSelect && (!service || (fixedService && service.id !== fixedService.id))) {
      return 'اختر الخدمة المطلوبة.';
    }
    if (field === citySelect) {
      if (!isCity(citySelect.value)) return 'اختر الإمارة.';
      if (service?.sharjahOnly && citySelect.value !== 'sharjah') return 'هذه الخدمة متاحة في الشارقة فقط.';
    }
    if (field === area) {
      if (area.value.trim().length < 2) return 'اكتب اسم المنطقة أو الحي من حرفين على الأقل.';
      if (area.value.length > 80) return 'اكتب اسم منطقة لا يتجاوز 80 حرفًا.';
    }
    if (field === property && !allowedProperties.has(property.value)) return 'اختر نوع العقار.';
    if (field === details && details.value.length > 600) return 'اكتب تفاصيل لا تتجاوز 600 حرف.';
    return '';
  }

  function validateFields(fieldsToCheck) {
    if (!validationAttempted) return [];
    fieldsToCheck.forEach(field => {
      const error = fieldErrors.get(field);
      if (!error) return;
      const text = validationMessage(field);
      error.textContent = text;
      error.hidden = !text;
      field.setCustomValidity(text);
      if (text) field.setAttribute('aria-invalid', 'true');
      else field.removeAttribute('aria-invalid');
    });
    const invalidFields = fields.filter(field => field.getAttribute('aria-invalid') === 'true');
    if (invalidFields.length) setStatus('راجع الحقول الموضّحة وأكمل البيانات المطلوبة.', true);
    else if (showingValidationStatus) setStatus('');
    return invalidFields;
  }

  function focusField(field) {
    field.focus({ preventScroll: true });
    (field.closest('.request-field') || field).scrollIntoView({ block: 'center' });
  }

  function normalizeContext(serviceId, city) {
    const service = fixedService || services.find(item => item.id === serviceId);
    return {
      service,
      city: service?.sharjahOnly ? 'sharjah' : isCity(city) ? city : '',
    };
  }

  function cityFromHash(hash) {
    if (hash === '#dubai') return 'dubai';
    if (hash === '#sharjah' || (fixedService && ['#start', '#areas'].includes(hash))) return 'sharjah';
    return '';
  }

  function contextFromUrl(url = new URL(window.location.href)) {
    const queryCity = url.searchParams.get('city');
    const city = cityFromHash(url.hash) ||
      (isCity(queryCity) ? queryCity : fixedService ? 'sharjah' : '');
    return normalizeContext(url.searchParams.get('service'), city);
  }

  function contextUrl(context, hash) {
    const url = new URL(window.location.href);
    // Only these two public identifiers are written. Never serialize form fields.
    url.searchParams.delete('city');
    url.searchParams.delete('service');
    if (context.city) url.searchParams.set('city', context.city);
    if (context.service) url.searchParams.set('service', context.service.id);
    url.hash = hash;
    return url;
  }

  function writeContext(context, method, hash) {
    const url = contextUrl(context, hash);
    if (url.href === window.location.href) return;
    // Personal request details and drafts remain in the form, not in history.state.
    window.history[method === 'push' ? 'pushState' : 'replaceState'](
      null, '', url.pathname + url.search + url.hash
    );
  }

  function updateRequestLinks() {
    requestLinks.forEach(link => {
      const serviceId = link.dataset.requestService || serviceSelect.value;
      const city = link.dataset.requestCity || citySelect.value;
      const context = normalizeContext(serviceId, city);
      const url = contextUrl(context, '#request');
      link.setAttribute('href', url.pathname + url.search + url.hash);
    });
  }

  function updateDirectoryLinks() {
    if (!fixedService) return;
    const context = normalizeContext(fixedService.id, citySelect.value);
    directoryLinks.forEach(({ link, originalUrl }) => {
      // Start from the destination, never from source queries or personal form fields.
      const url = new URL(originalUrl);
      url.search = '';
      if (context.city) url.searchParams.set('city', context.city);
      url.searchParams.set('service', context.service.id);
      link.setAttribute('href', url.pathname + url.search + url.hash);
    });
  }

  function applyContext(context) {
    serviceSelect.value = context.service?.id || '';
    citySelect.value = context.city;
    area.placeholder = context.city === 'sharjah' ? 'مثال: التعاون أو مويلح' :
      context.city === 'dubai' ? 'مثال: القصيص أو مردف' : 'مثال: التعاون أو القصيص';
    const sharjahOnly = Boolean(context.service?.sharjahOnly);
    dubaiOption.disabled = sharjahOnly;
    dubaiOption.hidden = sharjahOnly;
    cityNote.textContent = sharjahOnly ? 'هذه الخدمة متاحة في الشارقة فقط.' : '';
    detailsHelp.textContent = context.service ? context.service.hint : 'أضف التفاصيل التي تساعد الفريق على فهم الطلب.';
    invalidatePreview();
    updateRequestLinks();
    updateDirectoryLinks();
    validateFields([serviceSelect, citySelect]);
    if (context.city) {
      document.dispatchEvent(new CustomEvent('service-city-select', { detail: { city: context.city } }));
    }
  }

  function restoreContextFromUrl() {
    const url = new URL(window.location.href);
    const context = contextFromUrl(url);
    applyContext(context);
    // Normalize explicit context, including an old city anchor that overrides a query.
    // A first visit to an ordinary URL does not need an added query string.
    if (url.searchParams.has('city') || url.searchParams.has('service') || cityFromHash(url.hash)) {
      writeContext(context, 'replace', url.hash);
    }
  }

  function onFieldsChanged(event) {
    invalidatePreview();
    if (event.type === 'change' && [serviceSelect, citySelect].includes(event.target)) {
      const context = normalizeContext(serviceSelect.value, citySelect.value);
      applyContext(context);
      // The request anchor prevents an older #dubai/#sharjah anchor overriding this choice.
      writeContext(context, 'replace', '#request');
      return;
    }
    validateFields([serviceSelect, citySelect].includes(event.target) ? [serviceSelect, citySelect] : [event.target]);
  }
  form.addEventListener('input', onFieldsChanged);
  form.addEventListener('change', onFieldsChanged);

  form.addEventListener('submit', event => {
    event.preventDefault();
    validationAttempted = true;
    invalidatePreview();
    const service = selectedService();
    let cityCorrected = false;
    if (service?.sharjahOnly && (!fixedService || service.id === fixedService.id) && citySelect.value !== 'sharjah') {
      const context = normalizeContext(service.id, citySelect.value);
      applyContext(context);
      writeContext(context, 'replace', '#request');
      cityCorrected = true;
    }
    const invalidFields = validateFields(fields);
    if (invalidFields.length) {
      focusField(invalidFields[0]);
      return;
    }
    if (cityCorrected) {
      setStatus('العزل متاح في الشارقة فقط. راجع الإمارة وأعد تجهيز الرسالة.', true);
      focusField(citySelect);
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
    if (citySelect.value === 'dubai') {
      // No verified Al Nahrayn WhatsApp recipient is configured. Never send Dubai requests to Sharjah's number.
      whatsapp.href = 'https://bellsystem35.com/al-nahrayn/';
      whatsapp.textContent = 'فتح صفحة شركة النهرين في دبي';
      setStatus('تفاصيل طلب دبي جاهزة للمراجعة والنسخ. يفتح الزر صفحة شركة النهرين، ولا يرسل أي رسالة.');
    } else {
      whatsapp.href = `https://wa.me/971559550350?text=${encodeURIComponent(draft)}`;
      whatsapp.textContent = 'فتح الطلب في واتساب الشارقة';
      setStatus('الرسالة جاهزة للمراجعة. لم يُرسل الطلب إلى الشركة.');
    }
    preview.hidden = false;
    previewTitle.focus();
  });
  form.querySelector('.request-edit').addEventListener('click', () => {
    invalidatePreview();
    area.focus();
  });

  requestLinks.forEach(link => {
    link.addEventListener('click', event => {
      // New-tab, modified and download clicks use the real URL without changing this page.
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
          event.shiftKey || event.altKey || link.hasAttribute('download') ||
          (link.target && link.target !== '_self')) return;
      const url = new URL(link.href, window.location.href);
      if (url.origin !== window.location.origin || url.pathname !== window.location.pathname) return;
      event.preventDefault();
      const context = contextFromUrl(url);
      const contextChanged = (context.service?.id || '') !== serviceSelect.value ||
        context.city !== citySelect.value;
      writeContext(context, 'push', '#request');
      if (contextChanged) applyContext(context);
      const firstField = serviceSelect.value ? (citySelect.value ? area : citySelect) : serviceSelect;
      focusField(firstField);
    });
  });

  window.addEventListener('popstate', restoreContextFromUrl);
  window.addEventListener('hashchange', restoreContextFromUrl);
  // A restored page must not offer an old reviewed message after browser form restoration.
  window.addEventListener('pageshow', restoreContextFromUrl);
  restoreContextFromUrl();
  section.querySelector('[data-request-form]').append(form);
})();
