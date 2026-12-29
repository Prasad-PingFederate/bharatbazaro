/**
 * Same rule as dealbot/price_freshness.py: a price may be shown only while the time it was
 * read on Amazon (price_verified_at_epoch) is known and less than 24 hours old.
 */
export const PRICE_MAX_AGE_SEC = 24 * 3600;

export function priceIsFresh(epoch, nowSec = Date.now() / 1000) {
  const age = nowSec - Number(epoch || 0);
  return Number(epoch) > 0 && age >= -600 && age <= PRICE_MAX_AGE_SEC;
}
