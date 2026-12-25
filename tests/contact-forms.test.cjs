const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const analytics = fs.readFileSync(path.join(root, 'assets/analytics.js'), 'utf8');

function setup(filename, outcome, valid = true, base = 'https://nexus-pharma.sasa-eru.com') {
  const handlers = {};
  const button = {disabled: false};
  const success = {classList: {add() {}}, scrollIntoView() {}};
  const required = [{type: 'email', value: valid ? 'private@example.test' : '',
    dataset: {email: true}, closest: () => ({classList: {contains: () => true, toggle() {}}})}];
  const form = {id: 'contactForm', style: {},
    addEventListener: (name, cb) => { handlers[name] = cb; },
    querySelectorAll: selector => selector === '[data-required]' ? required : [],
    querySelector: selector => selector === '.form-submit' ? button : {value: 'fixed-option'}
  };
  const document = {
    title: 'Test', referrer: '', head: {appendChild() {}}, createElement: () => ({}),
    addEventListener() {}, querySelectorAll: () => [form],
    getElementById: id => id === 'contactForm' ? form : id === 'formSuccess' ? success : {value: ''}
  };
  const window = {location: new URL('/' + filename, base)};
  const requests = [];
  let resolveRequest;
  const context = vm.createContext({window, document, location: window.location, URLSearchParams,
    alert() {}, FormData: class { *[Symbol.iterator]() { yield ['email', 'private@example.test']; } },
    fetch: (url, options) => {
      requests.push({url, options});
      return new Promise((resolve, reject) => { resolveRequest = () => {
        if (outcome === 'network') reject(new Error('offline'));
        else resolve({ok: outcome !== 'http', json: () => Promise.resolve({success: outcome === 'success'})});
      }; });
    }
  });
  vm.runInContext(analytics, context);
  let script = [...fs.readFileSync(path.join(root, filename), 'utf8')
    .matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)]
    .filter(match => !/\bsrc=|application\/ld\+json/i.test(match[1])).at(-1)[2];
  if (filename === 'index.html') script = script.slice(script.indexOf('const trackMarketingEvent'));
  vm.runInContext(script, context);
  return {button, requests, window, submit: () => handlers.submit({preventDefault() {}}),
    resolve: () => resolveRequest(), events: () => (window.dataLayer || []).filter(args => args[0] === 'event')};
}

(async () => {
  for (const filename of ['index.html', 'professionals.html']) {
    for (const outcome of ['success', 'service', 'http', 'network']) {
      const state = setup(filename, outcome);
      state.submit();
      state.submit();
      assert.equal(state.requests.length, 1, 'Repeated submit while pending: ' + filename);
      assert.equal(state.button.disabled, true);
      state.resolve();
      await new Promise(resolve => setImmediate(resolve));
      const leads = state.events().filter(args => args[1] === 'generate_lead');
      assert.equal(leads.length, outcome === 'success' ? 1 : 0, filename + ' ' + outcome);
      assert.equal(state.events().filter(args => args[1] === 'nexus_form_submit').length, 1);
      assert.ok(!JSON.stringify(state.events()).includes('private@example.test'));
      if (outcome === 'success') {
        assert.equal(leads[0][2].lead_type, filename === 'index.html' ? 'owner_consultation' : 'professional_referral');
        state.submit();
        assert.equal(state.requests.length, 1, 'Completed form must not submit again');
      } else {
        assert.equal(state.button.disabled, false);
        assert.equal(state.events().filter(args => args[1] === 'form_error').length, 1);
        state.submit();
        assert.equal(state.requests.length, 2, 'Failed form must allow retry');
        state.resolve();
        await new Promise(resolve => setImmediate(resolve));
      }
    }
    const invalid = setup(filename, 'success', false);
    invalid.submit();
    assert.equal(invalid.requests.length, 0);
    assert.equal(invalid.events().filter(args => args[1] === 'form_error').length, 1);
    const local = setup(filename, 'success', true, 'http://127.0.0.1:4176');
    local.submit();
    local.resolve();
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(local.window.dataLayer, undefined, 'Local form must not queue any analytics');
  }
  console.log('Contact form success, failure, retry, privacy and duplicate-submit tests passed (mock requests only).');
})().catch(error => { console.error(error); process.exitCode = 1; });
