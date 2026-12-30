import test from 'node:test';
import assert from 'node:assert/strict';
import handler, { generateUnsubscribeToken } from '../api_handlers/price-alerts.js';

function makeRes() {
  const headers = {};
  let statusCode = 200;
  let body = null;
  return {
    setHeader(k, v) { headers[k] = v; },
    status(c) { statusCode = c; return this; },
    json(p) { body = p; return this; },
    send(p) { body = p; return this; },
    end() { return this; },
    get statusCode() { return statusCode; },
    get body() { return body; },
    get headers() { return headers; },
  };
}

test('G2: no secret refuses token generation, unsubscribe, and POST', async () => {
  const prevAlert = process.env.ALERT_TOKEN_SECRET;
  const prevCron = process.env.CRON_SECRET;
  delete process.env.ALERT_TOKEN_SECRET;
  delete process.env.CRON_SECRET;

  try {
    assert.throws(() => generateUnsubscribeToken('pa_test123'), /not configured/i);

    const resGet = makeRes();
    await handler(
      { method: 'GET', query: { action: 'unsubscribe', id: 'pa_test123', token: 'deadbeef' } },
      resGet
    );
    assert.equal(resGet.statusCode, 503);
    assert.equal(resGet.body?.ok, false);

    const resPost = makeRes();
    await handler(
      {
        method: 'POST',
        body: { asin: 'B08X3Q32H6', targetPrice: 2999, channel: 'browser' },
      },
      resPost
    );
    assert.equal(resPost.statusCode, 503);
    assert.equal(resPost.body?.ok, false);
  } finally {
    if (prevAlert !== undefined) process.env.ALERT_TOKEN_SECRET = prevAlert;
    if (prevCron !== undefined) process.env.CRON_SECRET = prevCron;
  }
});

test('G2: configured secret enables deterministic HMAC token and rejects wrong token', async () => {
  const prevAlert = process.env.ALERT_TOKEN_SECRET;
  process.env.ALERT_TOKEN_SECRET = 'unit-test-secret-xyz';

  try {
    const tok1 = generateUnsubscribeToken('pa_test123');
    const tok2 = generateUnsubscribeToken('pa_test123');
    assert.equal(tok1.length, 32);
    assert.equal(tok1, tok2);

    const resBad = makeRes();
    await handler(
      { method: 'GET', query: { action: 'unsubscribe', id: 'pa_test123', token: 'wrong-token' } },
      resBad
    );
    assert.equal(resBad.statusCode, 403);
    assert.equal(resBad.body?.ok, false);

    // 32 UTF-16 chars but 64 UTF-8 bytes must return 403, not throw RangeError (500)
    const resMultibyte = makeRes();
    await handler(
      { method: 'GET', query: { action: 'unsubscribe', id: 'pa_test123', token: 'é'.repeat(32) } },
      resMultibyte
    );
    assert.equal(resMultibyte.statusCode, 403);
    assert.equal(resMultibyte.body?.ok, false);

    const resGood = makeRes();
    await handler(
      { method: 'GET', query: { action: 'unsubscribe', id: 'pa_test123', token: tok1 } },
      resGood
    );
    assert.equal(resGood.statusCode, 200);
  } finally {
    if (prevAlert !== undefined) process.env.ALERT_TOKEN_SECRET = prevAlert;
    else delete process.env.ALERT_TOKEN_SECRET;
  }
});
