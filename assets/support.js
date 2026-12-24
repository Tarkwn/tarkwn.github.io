/* Sends the contact page's ticket form to the Google Sheets ticket desk (Docs/support-desk). */
(function () {
  var form = document.getElementById('ticket-form');
  if (!form) return;
  var button = form.querySelector('.tk-send'), done = document.getElementById('ticket-done');
  var label = button.textContent, order = form.querySelector('.tk-order'), id = '';
  var local = location.hostname === 'localhost';
  var endpoint = form.dataset.endpoint || (local ? 'http://localhost:8790/' : '');

  function newId() { id = Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 12); }
  function show(error) {
    form.querySelectorAll('.tk-error').forEach(function (p) { p.hidden = p.dataset.error !== error; });
  }
  function topicChanged() {
    var topic = form.elements.topic.value;
    order.hidden = topic !== 'purchase';
    var needed = topic === 'bug' || topic === 'progress';
    form.elements.device.required = needed;
    form.elements.device.pattern = needed ? '.*\\S.*' : '.*';
    form.querySelector('.tk-optional').hidden = needed;
  }
  function busy(on) { button.disabled = on; button.textContent = on ? button.dataset.sending : label; }

  newId();
  topicChanged();
  form.addEventListener('change', topicChanged);
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (button.disabled) return;
    var f = form.elements, topic = f.topic.value;
    show('');
    busy(true);
    // Plain text keeps the request simple: Apps Script cannot answer a CORS preflight.
    fetch(endpoint || 'about:blank', {
      method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body: JSON.stringify({
        id: id, game: f.game.value, topic: topic, lang: document.documentElement.lang.toLowerCase(), email: f.email.value,
        device: f.device.value, order: topic === 'purchase' ? f.order.value : '', message: f.message.value, website: f.website.value
      })
    }).then(function (r) { return r.json(); }).then(function (r) {
      busy(false);
      if (!r.ok) return show(r.error === 'busy' ? 'busy' : 'failed');
      done.querySelector('.tk-number').textContent = r.ticket;
      done.querySelector('.tk-mailed').hidden = !r.mailed;
      form.hidden = true;
      done.hidden = false;
      done.focus();
    }).catch(function () { busy(false); show('failed'); });
  });
  document.getElementById('ticket-again').addEventListener('click', function () {
    var f = form.elements.message;
    f.value = '';
    newId();
    done.hidden = true;
    form.hidden = false;
    f.focus();
  });
})();
