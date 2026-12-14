function toggleNav(btn) {
  // Hauteur du menu calculée depuis le bas réel du header (barre de statut au-dessus en haut de page)
  const header = btn.closest('.site-header');
  if (header) document.documentElement.style.setProperty('--menu-top', header.getBoundingClientRect().bottom + 'px');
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
// FAQ : état annoncé (aria-expanded) et réponse fermée hors du clavier et des lecteurs d'écran (inert).
function setFaq(item, open) {
  item.classList.toggle('open', open);
  item.querySelector('.faq-q').setAttribute('aria-expanded', open ? 'true' : 'false');
  item.querySelector('.faq-a').inert = !open;
}
document.querySelectorAll('.faq-item').forEach(function(item, n) {
  const a = item.querySelector('.faq-a');
  a.id = a.id || 'faq-a-' + (n + 1);
  item.querySelector('.faq-q').setAttribute('aria-controls', a.id);
  setFaq(item, item.classList.contains('open'));
});
function toggleFaq(btn) {
  const item = btn.parentElement;
  const wasOpen = item.classList.contains('open');
  document.querySelectorAll('.faq-item').forEach(i => setFaq(i, false));
  if (!wasOpen) setFaq(item, true);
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
// un seul texte pour toutes les pages, placé juste après le lien d'évitement (atteint au 2e Tab).
let rgpdBanner = null;
let rgpdOpener = null;
function showRgpdBanner(opener) {
  if (!rgpdBanner) {
    rgpdBanner = document.createElement('div');
    rgpdBanner.className = 'rgpd-banner';
    rgpdBanner.setAttribute('role', 'region');
    rgpdBanner.setAttribute('aria-label', 'Cookies');
    rgpdBanner.innerHTML =
      '<p class="rgpd-text"><strong>Cookies Google</strong>&nbsp;: le formulaire de devis et la carte en déposent quand ils s\'affichent. Si vous refusez, un bouton vous permettra d\'afficher l\'un ou l\'autre plus tard. <a href="/confidentialite.html">En savoir plus</a></p>' +
      '<div class="rgpd-actions"><button type="button" class="rgpd-refuse">Refuser</button><button type="button" class="rgpd-accept">Tout accepter</button></div>';
    rgpdBanner.querySelector('.rgpd-refuse').addEventListener('click', refuseRgpd);
    rgpdBanner.querySelector('.rgpd-accept').addEventListener('click', acceptRgpd);
    const skip = document.querySelector('.skip-link');
    if (skip) skip.after(rgpdBanner); else document.body.prepend(rgpdBanner);
    // Remesure si le bandeau change de taille (polices chargées, rotation, zoom texte).
    if ('ResizeObserver' in window) new ResizeObserver(syncRgpdLayout).observe(rgpdBanner);
  }
  rgpdBanner.classList.remove('hidden');
  syncRgpdLayout();
  if (opener) {
    rgpdOpener = opener;
    rgpdBanner.querySelector('button').focus();
  }
}
// Classe + hauteur réelle sur <html> : la CSS réserve la place sans :has() ni valeur fixe.
function syncRgpdLayout() {
  const open = !!rgpdBanner && !rgpdBanner.classList.contains('hidden');
  document.documentElement.classList.toggle('rgpd-open', open);
  if (open) document.documentElement.style.setProperty('--rgpd-h', rgpdBanner.offsetHeight + 'px');
}
window.addEventListener('resize', syncRgpdLayout); // repli sans ResizeObserver
function hideRgpdBanner() {
  if (!rgpdBanner) return;
  const focusInBanner = rgpdBanner.contains(document.activeElement);
  rgpdBanner.classList.add('hidden');
  syncRgpdLayout();
  if (rgpdOpener) { rgpdOpener.focus(); rgpdOpener = null; }
  else if (focusInBanner) {
    // Bandeau ouvert au chargement : sans opener, le focus tomberait sur <body>.
    const main = document.getElementById('main');
    if (main) { main.setAttribute('tabindex', '-1'); main.focus({ preventScroll: true }); }
  }
}
function acceptRgpd() {
  const c = { forms: true, maps: true };
  saveConsent(c);
  hideRgpdBanner();
  // Safari ne compense pas la hauteur ajoutée au-dessus du point de lecture (iframe du
  // formulaire : ~260 px → 2450 px) : on garde à sa place l'élément au milieu de l'écran.
  // Chromium le fait déjà (scroll anchoring) : l'écart mesuré y est nul.
  const anchor = document.elementFromPoint(window.innerWidth / 2, window.innerHeight / 2);
  const keep = anchor && !anchor.closest('[data-consent-frame], .rgpd-banner, .sticky-cta, .site-header') ? anchor : null;
  const before = keep ? keep.getBoundingClientRect().top : 0;
  loadConsentedFrames(c);
  if (keep) {
    const shift = keep.getBoundingClientRect().top - before;
    if (Math.abs(shift) > 1) window.scrollBy({ top: shift, behavior: 'instant' }); // pas le défilement doux du site
  }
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
// Le bouton est passé en argument : Safari et Firefox macOS ne donnent pas le focus à un bouton cliqué.
function manageCookies(btn) {
  showRgpdBanner(btn || document.activeElement);
}
(function() {
  const c = readConsent();
  if (c) loadConsentedFrames(c);
  else showRgpdBanner(false);
})();

// Sticky CTA : se masque tant qu'un CTA en-page (ou le formulaire) est visible
(function() {
  const stickyCta = document.querySelector('.sticky-cta');
  if (!stickyCta) return;
  if (!('IntersectionObserver' in window)) return;

  // Heros (accueil, landings), bandes et boutons en-page, sections formulaire.
  // Pas les boutons des portes de consentement : la barre (Itinéraire) reste utile près de la carte.
  const targets = document.querySelectorAll('.hero-daily, .sub-hero, .path.dark .btn, .cta-inline:not(.consent-load-btn), .cta-offres, .cta-box, #contact, #devis');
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

// ── Galerie : boutons précédent/suivant (le défilement au doigt est natif)
(function() {
  const track = document.getElementById('galerie-track');
  if (!track) return;
  const btns = document.querySelectorAll('.galerie-btn');
  const update = function() {
    const max = track.scrollWidth - track.clientWidth - 2;
    // aria-disabled, pas disabled : un bouton désactivé sous le focus le renverrait sur <body>
    btns.forEach(function(b) { b.setAttribute('aria-disabled', b.dataset.dir === '-1' ? track.scrollLeft <= 2 : track.scrollLeft >= max); });
  };
  btns.forEach(function(b) {
    b.addEventListener('click', function() {
      if (b.getAttribute('aria-disabled') === 'true') return;
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      track.scrollBy({ left: Number(b.dataset.dir) * track.clientWidth * 0.9, behavior: reduce ? 'auto' : 'smooth' });
    });
  });
  track.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  update();
})();

// ── Ardoise du hero : une vraie ardoise différente à chaque visite
// (pas de src dans le HTML : une seule image téléchargée ; repli <noscript>)
(function() {
  const img = document.querySelector('.slate .slate-photo');
  if (!img) return;
  const ardoises = [
    ['assets/images/ardoise-1.webp', 'Ardoise du foodtruck écrite à la craie : poulet à la crème, champignons et lardons, purée maison, burgers ou tenders panés et frites'],
    ['assets/images/ardoise-2.webp', 'Ardoise du foodtruck écrite à la craie : curry orange au porc ou végétarien, burgers ou tenders et frites'],
    ['assets/images/ardoise-3.webp', 'Ardoise du foodtruck écrite à la craie : croziflette au reblochon, saucisse et chanterelles, hot-dog garni, porc pané'],
    ['assets/images/ardoise-4.webp', 'Ardoise du foodtruck écrite à la craie : petit salé aux lentilles, porc pané frites ou riz, dessert']
  ];
  const pick = ardoises[Math.floor(Math.random() * ardoises.length)];
  img.src = pick[0];
  img.alt = pick[1];
})();
