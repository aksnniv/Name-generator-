(function () {
  'use strict';

  var HOW_MANY = 10;
  var COMMON_SHARE = 0.15;   // lists are ordered by popularity; "common" = top 15 %

  // Normalise both datasets to [{latin, arabic?}] lists.
  function wrapPlain(list) { return list.map(function (n) { return { latin: n }; }); }
  function wrapPairs(list) { return list.map(function (p) { return { latin: p[0], arabic: p[1] }; }); }

  var DATA = {
    british: {
      male: wrapPlain(window.NAMES_BRITISH.male),
      female: wrapPlain(window.NAMES_BRITISH.female),
      surnames: wrapPlain(window.NAMES_BRITISH.surnames)
    },
    iraqi: {
      male: wrapPairs(window.NAMES_IRAQI.male),
      female: wrapPairs(window.NAMES_IRAQI.female),
      surnames: wrapPairs(window.NAMES_IRAQI.surnames)
    }
  };

  var state = { origin: 'british', gender: 'male' };
  var list = document.getElementById('names');
  var commonBox = document.getElementById('common');
  var stats = document.getElementById('stats');

  function randomInt(n) {
    if (window.crypto && window.crypto.getRandomValues) {
      var buf = new Uint32Array(1);
      window.crypto.getRandomValues(buf);
      return buf[0] % n;
    }
    return Math.floor(Math.random() * n);
  }

  function pool(arr) {
    if (!commonBox.checked) return arr;
    return arr.slice(0, Math.max(50, Math.round(arr.length * COMMON_SHARE)));
  }

  function pick(arr, used) {
    for (var tries = 0; tries < 20; tries++) {
      var item = arr[randomInt(arr.length)];
      if (!used[item.latin]) { used[item.latin] = true; return item; }
    }
    return arr[randomInt(arr.length)];
  }

  function generate() {
    var d = DATA[state.origin];
    var firsts = pool(d[state.gender]);
    var lasts = pool(d.surnames);
    var usedF = {}, usedL = {};
    list.innerHTML = '';
    for (var i = 0; i < HOW_MANY; i++) {
      var f = pick(firsts, usedF);
      var l = pick(lasts, usedL);
      var latin = f.latin + ' ' + l.latin;
      var li = document.createElement('li');
      var btn = document.createElement('button');
      btn.className = 'name';
      btn.type = 'button';
      btn.title = 'Copy';
      var spanL = document.createElement('span');
      spanL.className = 'latin';
      spanL.textContent = latin;
      btn.appendChild(spanL);
      if (f.arabic) {
        var spanA = document.createElement('span');
        spanA.className = 'arabic';
        spanA.lang = 'ar';
        spanA.textContent = f.arabic + ' ' + l.arabic;
        btn.appendChild(spanA);
      }
      btn.addEventListener('click', copy.bind(null, btn, latin));
      li.appendChild(btn);
      list.appendChild(li);
    }
  }

  function copy(btn, text) {
    var done = function () {
      btn.classList.add('copied');
      setTimeout(function () { btn.classList.remove('copied'); }, 1200);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () {});
    } else {
      var ta = document.createElement('textarea');
      ta.value = text; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch (e) {}
      document.body.removeChild(ta);
    }
  }

  function fmt(n) { return n.toLocaleString('en-GB'); }

  function updateStats() {
    var d = DATA[state.origin];
    var label = state.origin === 'british' ? 'British English' : 'Iraqi';
    stats.textContent = label + ': ' + fmt(d.male.length) + ' male and ' + fmt(d.female.length) +
      ' female first names, ' + fmt(d.surnames.length) + ' surnames.';
  }

  document.querySelectorAll('.choice').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var group = btn.dataset.group;
      state[group] = btn.dataset.value;
      document.querySelectorAll('.choice[data-group="' + group + '"]').forEach(function (b) {
        b.setAttribute('aria-pressed', String(b === btn));
      });
      updateStats();
      generate();
    });
  });
  commonBox.addEventListener('change', generate);
  document.getElementById('generate').addEventListener('click', generate);
  document.addEventListener('keydown', function (e) {
    if ((e.key === ' ' || e.key === 'Enter') && e.target === document.body) { e.preventDefault(); generate(); }
  });

  updateStats();
  generate();
})();
