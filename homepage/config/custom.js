// Unterwegs (über Tailscale) zeigen die Links sonst auf die Heim-IP 192.168.178.140, die von außen
// nicht erreichbar ist. Wird die Seite über eine andere Adresse geöffnet (z. B. http://homeserver:3003),
// ersetzt dieses Skript die Heim-IP in allen Links durch genau diese Adresse.
(function () {
  var LAN = '192.168.178.140';
  var host = window.location.hostname;
  if (!host || host === LAN) return;
  function umschreiben() {
    document.querySelectorAll('a[href*="' + LAN + '"]').forEach(function (a) {
      a.href = a.href.split('//' + LAN).join('//' + host);
    });
  }
  umschreiben();
  new MutationObserver(umschreiben).observe(document.documentElement, { childList: true, subtree: true });
})();
