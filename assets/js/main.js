function toggleNav(btn) {
  btn.classList.toggle('open');
  btn.setAttribute('aria-expanded', btn.classList.contains('open'));
  document.getElementById('navMobile').classList.toggle('open');
}
function closeNav() {
  const btn = document.querySelector('.nav-burger');
  btn?.classList.remove('open');
  btn?.setAttribute('aria-expanded', 'false');
  document.getElementById('navMobile')?.classList.remove('open');
}
function toggleFaq(btn) {
  const item = btn.parentElement;
  const wasOpen = item.classList.contains('open');
  document.querySelectorAll('.faq-item').forEach(i => i.classList.remove('open'));
  if (!wasOpen) item.classList.add('open');
}
// Consent gate : les iframes tierces (Google Forms, Google Maps) ne chargent
// leur src qu'après acceptation du bandeau ou clic explicite sur l'embed concerné.
function loadConsentFrame(wrapper) {
  if (!wrapper) return;
  const iframe = wrapper.querySelector('iframe[data-src]');
  if (!iframe || iframe.getAttribute('src')) return;
  if (wrapper.classList.contains('gform-wrapper')) {
    // Formulaire d'une seule page : chaque rechargement alterne confirmation (après « Envoyer »)
    // et formulaire (« Envoyer une autre réponse »). Sans ça, sur mobile, l'iframe très haute
    // laisse le visiteur devant un grand blanc, la confirmation étant en haut.
    let loads = 0;
    iframe.addEventListener('load', function() {
      loads++;
      if (loads < 2) return;
      wrapper.classList.toggle('gform-sent', loads % 2 === 0);
      wrapper.scrollIntoView({ block: 'start' });
    });
  }
  iframe.setAttribute('src', iframe.dataset.src);
  iframe.classList.remove('hidden');
  wrapper.querySelector('.consent-gate')?.classList.add('hidden');
}
function loadAllConsentFrames() {
  document.querySelectorAll('[data-consent-frame]').forEach(loadConsentFrame);
}
function acceptRgpd() {
  document.getElementById('rgpdBanner')?.classList.add('hidden');
  try { localStorage.setItem('rgpd_ok', '1'); } catch(e) {}
  loadAllConsentFrames();
}
function refuseRgpd() {
  document.getElementById('rgpdBanner')?.classList.add('hidden');
  try { localStorage.setItem('rgpd_ok', '0'); } catch(e) {}
}
document.querySelectorAll('[data-consent-frame] [data-consent-load]').forEach(function(btn) {
  btn.addEventListener('click', function() {
    // Un clic explicite sur un embed vaut acceptation globale : évite de re-demander sur chaque page.
    loadConsentFrame(btn.closest('[data-consent-frame]'));
    acceptRgpd();
  });
});
function manageCookies(el) {
  try { localStorage.removeItem('rgpd_ok'); } catch(e) {}
  if (document.getElementById('rgpdBanner')) {
    location.reload();
    return;
  }
  if (!el) return;
  if (!el.dataset.originalText) el.dataset.originalText = el.textContent;
  clearTimeout(el._resetTimer);
  el.textContent = 'Cookies réinitialisés ✓';
  el._resetTimer = setTimeout(function() { el.textContent = el.dataset.originalText; }, 2500);
}
(function() {
  let choice = null;
  try { choice = localStorage.getItem('rgpd_ok'); } catch(e) {}
  if (choice !== null) {
    document.getElementById('rgpdBanner')?.classList.add('hidden');
    if (choice === '1') loadAllConsentFrames();
  }
})();

// Sticky CTA : se masque tant qu'un CTA en-page (ou le formulaire) est visible
(function() {
  const stickyCta = document.querySelector('.sticky-cta');
  if (!stickyCta || !('IntersectionObserver' in window)) return;

  // Heros (accueil, landings), bandes et boutons en-page, sections formulaire.
  // Pas les boutons des portes de consentement : la barre (Itinéraire) reste utile près de la carte.
  const targets = document.querySelectorAll('.hero-daily, .sub-hero, .transition-band a, .cta-inline:not(.consent-load-btn), .cta-offres, .cta-box, #contact, #devis');
  const visible = new Set();

  // threshold 0 : une cible plus haute que l'écran (formulaire) compte dès qu'elle entre.
  // rootMargin bas = hauteur de la barre : une cible cachée sous la barre ne compte pas.
  const observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting) visible.add(entry.target);
      else visible.delete(entry.target);
    });
    stickyCta.classList.toggle('hidden-cta', visible.size > 0);
  }, { rootMargin: '0px 0px -80px 0px' });

  targets.forEach(function(el) { observer.observe(el); });
})();
