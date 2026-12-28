/* GRIPORA: optional, consent-based measurement. No Google request before opt-in. */
(() => {
  'use strict';
  if (document.getElementById('gripora-privacy-control')) return;
  const ID = 'G-2NQPK0PF58';
  const KEY = 'gripora_analytics_choice_v1';
  const TTL = 180 * 24 * 60 * 60 * 1000;
  let granted = false, initialized = false;
  const originalLinks = new Map();
  const denied = {analytics_storage:'denied', ad_storage:'denied',
    ad_user_data:'denied', ad_personalization:'denied'};
  const locationForAnalytics = () => {
    const url = new URL(location.origin + location.pathname);
    const query = new URLSearchParams(location.search);
    for (const name of ['utm_source','utm_medium','utm_campaign','utm_content']) {
      const value = query.get(name);
      // Only collect ordinary campaign tags, never arbitrary URL query strings.
      if (value && /^[a-z0-9_-]{1,80}$/i.test(value)) url.searchParams.set(name, value);
    }
    return url.href;
  };
  const referrerForAnalytics = () => {
    try { return new URL(document.referrer).origin + '/'; } catch (_) { return ''; }
  };
  function readChoice() {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY));
      if (saved && Date.now() - saved.at < TTL &&
          ['granted','denied'].includes(saved.choice)) return saved.choice;
    } catch (_) {}
    return '';
  }
  function saveChoice(choice) {
    try { localStorage.setItem(KEY, JSON.stringify({choice, at:Date.now()})); } catch (_) {}
  }
  function clearCookies() {
    for (const item of document.cookie.split(';')) {
      const name = item.trim().split('=')[0];
      if (!/^_ga(?:_|$)/.test(name)) continue;
      for (const domain of ['', '; domain=' + location.hostname, '; domain=.griporagloves.com']) {
        document.cookie = name + '=; Max-Age=0; path=/' + domain + '; SameSite=Lax';
      }
    }
  }
  function enable() {
    granted = true;
    window['ga-disable-' + ID] = false;
    if (initialized) {
      window.gtag('consent', 'update', {...denied, analytics_storage:'granted'});
      return;
    }
    initialized = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    window.gtag('consent', 'default', denied);
    window.gtag('consent', 'update', {...denied, analytics_storage:'granted'});
    window.gtag('js', new Date());
    window.gtag('config', ID, {
      send_page_view:false, allow_google_signals:false, allow_ad_personalization_signals:false,
      cookie_expires:90*24*60*60, cookie_update:false,
      page_location:locationForAnalytics(), page_referrer:referrerForAnalytics(),
      page_title:document.title
    });
    window.gtag('event', 'page_view');
    const tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID;
    document.head.append(tag);
  }
  function disable() {
    granted = false;
    window['ga-disable-' + ID] = true;
    if (initialized && window.gtag) window.gtag('consent','update',denied);
    for (const [link, href] of originalLinks) link.setAttribute('href', href);
    originalLinks.clear();
    clearCookies();
  }
  function inquiryReference() {
    const bytes = new Uint8Array(8);
    crypto.getRandomValues(bytes);
    return 'GP-' + Array.from(bytes, b => b.toString(16).padStart(2,'0')).join('').toUpperCase();
  }
  function addReference(href, ref) {
    const split = href.indexOf('?');
    const base = split === -1 ? href : href.slice(0,split);
    const parts = split === -1 ? [] : href.slice(split+1).split('&');
    const index = parts.findIndex(p => /^subject=/i.test(p));
    let subject = 'GRIPORA Enquiry';
    if (index !== -1) {
      try { subject = decodeURIComponent(parts[index].slice(parts[index].indexOf('=')+1)); }
      catch (_) { return null; }
    }
    const field = 'subject=' + encodeURIComponent(subject + ' [Ref: ' + ref + ']');
    if (index === -1) parts.push(field); else parts[index] = field;
    return base + '?' + parts.join('&');
  }
  document.addEventListener('click', event => {
    if (!granted || !initialized || event.defaultPrevented || !event.isTrusted) return;
    const link = event.target instanceof Element ? event.target.closest('a[href]') : null;
    if (!link) return;
    const href = originalLinks.get(link) || link.getAttribute('href');
    if (!href || !/^mailto:[^?]*@griporagloves\.com(?:\?|$)/i.test(href)) return;
    try {
      const ref = inquiryReference();
      const withRef = addReference(href, ref);
      if (!withRef) return;
      originalLinks.set(link, href);
      link.setAttribute('href', withRef);
      window.gtag('event', 'email_inquiry_click', {inquiry_ref:ref, transport_type:'beacon'});
      // The browser opens the buyer's existing mail client normally; restore the link afterward.
      setTimeout(() => {
        if (link.getAttribute('href') === withRef) {
          link.setAttribute('href', href);
          originalLinks.delete(link);
        }
      }, 1000);
    } catch (_) { /* The regular contact link remains available. */ }
  }, true);

  const host = document.createElement('div');
  host.id = 'gripora-privacy-control';
  const shadow = host.attachShadow({mode:'open'});
  const style = document.createElement('style');
  style.textContent = `
    :host{all:initial;position:fixed;right:12px;bottom:12px;z-index:90;
      max-width:calc(100vw - 24px);font:14px/1.45 Arial,sans-serif;color:#171717}
    *{box-sizing:border-box}
    [hidden]{display:none!important}
    button{font:inherit;cursor:pointer;border:1px solid #474747;border-radius:5px;
      padding:8px 11px;background:#fff;color:#171717;font-weight:600}
    button:focus-visible,a:focus-visible{outline:3px solid #1676cf;outline-offset:2px}
    .panel{width:350px;max-width:100%;max-height:calc(100vh - 24px);overflow:auto;
      background:#fff;border:1px solid #d5d5d5;border-radius:9px;box-shadow:0 3px 18px #0003;padding:13px}
    h2{font:600 15px/1.35 Arial,sans-serif;margin:0 0 5px}
    p{font:inherit;margin:0 0 9px}
    .actions{display:flex;gap:8px;flex-wrap:wrap}
    .actions button{flex:1 1 auto}
    .more{font:inherit;color:#303030;border:0;background:transparent;text-decoration:underline;padding:5px 0 0}
    .settings{font-size:12px;font-weight:400;padding:5px 8px;border:1px solid #ccc;box-shadow:0 1px 4px #0002}
    .detail{font-size:12px;border-top:1px solid #e4e4e4;margin-top:7px;padding-top:8px}
    a{color:#164f89;text-decoration:underline}
  `;
  const panel = document.createElement('section');
  panel.className = 'panel';
  panel.setAttribute('role','region');
  panel.setAttribute('aria-label','Privacy and analytics preferences');
  panel.innerHTML = `
    <h2>Privacy &amp; analytics</h2>
    <p>Optional analytics help us understand how buyers find our website. You can accept or reject without affecting access.</p>
    <div class="actions"><button type="button" id="reject">Reject analytics</button><button type="button" id="accept">Accept analytics</button></div>
    <button type="button" class="more" id="details" aria-expanded="false">Privacy details</button>
    <div class="detail" id="privacy" hidden>
      <p>GRIPORA GLOVES uses Google Analytics only with your permission to measure pages visited, approximate country, referring site, campaign and email-link clicks. Google Analytics uses measurement cookies; advertising personalization and Google signals are disabled.</p>
      <p>When you click our email link with analytics enabled, a random reference is added to the subject so we can match the inquiry to its visit source. We do not send your email address, name or message content to Analytics. Sending an email remains your choice.</p>
      <p>Your preference is stored locally for up to 180 days. You may change it at any time here. Rejecting disables analytics and clears its cookies on this device; it does not remove data collected previously.</p>
      <p>Read <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">how Google uses data</a>. For privacy questions, contact <a href="mailto:ibtesam@griporagloves.com">ibtesam@griporagloves.com</a>.</p>
    </div>`;
  const settings = document.createElement('button');
  settings.type = 'button';
  settings.className = 'settings';
  settings.textContent = 'Privacy & analytics';
  settings.setAttribute('aria-label','Change privacy and analytics preferences');
  shadow.append(style,panel,settings);
  document.body.append(host);
  const details = shadow.getElementById('details');
  const privacy = shadow.getElementById('privacy');
  const accept = shadow.getElementById('accept');
  const reject = shadow.getElementById('reject');
  const showSettings = () => {panel.hidden=false;settings.hidden=true;details.focus();};
  const closeSettings = () => {panel.hidden=true;settings.hidden=false;privacy.hidden=true;details.setAttribute('aria-expanded','false');};
  function choose(choice) {
    saveChoice(choice);
    if (choice === 'granted') enable(); else disable();
    closeSettings();
    settings.focus();
  }
  accept.addEventListener('click', () => choose('granted'));
  reject.addEventListener('click', () => choose('denied'));
  settings.addEventListener('click', showSettings);
  details.addEventListener('click', () => {
    privacy.hidden = !privacy.hidden;
    details.setAttribute('aria-expanded', String(!privacy.hidden));
  });
  window.addEventListener('storage', e => {
    if (e.key !== KEY) return;
    const next = readChoice();
    if (next === 'granted') enable(); else disable();
    if (next) closeSettings(); else showSettings();
  });
  const choice = readChoice();
  if (choice === 'granted') { enable(); closeSettings(); }
  else { disable(); if (choice === 'denied') closeSettings(); else settings.hidden=true; }
})();
