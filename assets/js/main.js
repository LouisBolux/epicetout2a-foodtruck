function toggleNav(btn) {
  btn.classList.toggle('open');
  btn.setAttribute('aria-expanded', btn.classList.contains('open'));
  document.getElementById('navMobile')?.classList.toggle('open');
}
function closeNav() {
  const btn = document.querySelector('.nav-burger');
  btn?.classList.remove('open');
  btn?.setAttribute('aria-expanded', 'false');
  document.getElementById('navMobile')?.classList.remove('open');
}
// Échap ferme le menu et rend le focus au burger
document.addEventListener('keydown', function(e) {
  const btn = document.querySelector('.nav-burger.open');
  if (e.key !== 'Escape' || !btn) return;
  closeNav();
  btn.focus();
});
// Liens vers un nouvel onglet : signalés aux lecteurs d'écran
document.querySelectorAll('a[target="_blank"]').forEach(function(a) {
  a.insertAdjacentHTML('beforeend', '<span class="visually-hidden" lang="fr"> (nouvel onglet)</span>');
});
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
// Consentement par service (data-consent-frame="forms" | "maps"), daté :
// au-delà de 13 mois (recommandation CNIL), le bandeau redemande.
const CONSENT_KEY = 'consent';
const CONSENT_MAX_AGE = 395 * 24 * 3600 * 1000;
function readConsent() {
  try {
    const c = JSON.parse(localStorage.getItem(CONSENT_KEY));
    if (c && Date.now() - c.t < CONSENT_MAX_AGE) return c;
  } catch(e) {}
  return null;
}
function saveConsent(c) {
  c.t = Date.now();
  // Stockage bloqué : le choix vaut pour cette page seulement, le bandeau reviendra.
  try {
    localStorage.setItem(CONSENT_KEY, JSON.stringify(c));
    localStorage.removeItem('rgpd_ok'); // ancien consentement groupé, sans date
  } catch(e) {}
}
function loadConsentedFrames(c) {
  document.querySelectorAll('[data-consent-frame]').forEach(function(w) {
    if (c[w.dataset.consentFrame]) loadConsentFrame(w);
  });
}
// Bandeau construit ici : absent sans JS, pas de flash pour qui a déjà choisi,
// un seul texte pour toutes les pages, placé en tête du DOM (atteint en premier au clavier).
let rgpdBanner = null;
let rgpdOpener = null;
function showRgpdBanner(fromButton) {
  if (!rgpdBanner) {
    rgpdBanner = document.createElement('div');
    rgpdBanner.className = 'rgpd-banner';
    rgpdBanner.setAttribute('role', 'region');
    rgpdBanner.setAttribute('aria-label', 'Cookies');
    rgpdBanner.innerHTML =
      '<p class="rgpd-text"><strong>Cookies Google</strong>&nbsp;: le formulaire de devis et la carte en déposent quand ils s\'affichent. Tout accepter, ou refuser et afficher chacun plus tard. <a href="/confidentialite.html">En savoir plus</a></p>' +
      '<div class="rgpd-actions"><button type="button" class="rgpd-refuse">Refuser</button><button type="button" class="rgpd-accept">Accepter</button></div>';
    rgpdBanner.querySelector('.rgpd-refuse').addEventListener('click', refuseRgpd);
    rgpdBanner.querySelector('.rgpd-accept').addEventListener('click', acceptRgpd);
    document.body.prepend(rgpdBanner);
  }
  rgpdBanner.classList.remove('hidden');
  if (fromButton) {
    rgpdOpener = document.activeElement;
    rgpdBanner.querySelector('button').focus();
  }
}
function hideRgpdBanner() {
  if (!rgpdBanner) return;
  rgpdBanner.classList.add('hidden');
  if (rgpdOpener) { rgpdOpener.focus(); rgpdOpener = null; }
}
function acceptRgpd() {
  const c = { forms: true, maps: true };
  saveConsent(c);
  hideRgpdBanner();
  loadConsentedFrames(c);
}
function refuseRgpd() {
  saveConsent({ forms: false, maps: false });
  hideRgpdBanner();
  // Rouvert via « Gérer mes cookies » après un accord : décharge les iframes déjà affichées.
  if (document.querySelector('[data-consent-frame] iframe[src]')) location.reload();
}
document.querySelectorAll('[data-consent-frame] [data-consent-load]').forEach(function(btn) {
  btn.addEventListener('click', function() {
    // Un clic sur un embed n'accepte que ce service (pas la carte quand on affiche le formulaire).
    const wrapper = btn.closest('[data-consent-frame]');
    loadConsentFrame(wrapper);
    const c = readConsent() || {};
    c[wrapper.dataset.consentFrame] = true;
    saveConsent(c);
    rgpdOpener = null; // garder le focus ici, pas de saut vers « Gérer mes cookies »
    hideRgpdBanner();
    // Le bouton disparaît : le focus passe à l'iframe qui le remplace
    wrapper.querySelector('iframe')?.focus();
  });
});
function manageCookies() {
  showRgpdBanner(true);
}
(function() {
  const c = readConsent();
  if (c) loadConsentedFrames(c);
  else showRgpdBanner(false);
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
