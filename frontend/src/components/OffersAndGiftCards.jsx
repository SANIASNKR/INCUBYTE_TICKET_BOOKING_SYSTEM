import { useState } from "react";
import { api } from "../api.js";
import { formatINR } from "../constants.js";

export function OffersView({ offers, onUseCode, onBack }) {
  const [copiedCode, setCopiedCode] = useState("");
  const [testCode, setTestCode] = useState("");
  const [testAmount, setTestAmount] = useState("1000");
  const [validationResult, setValidationResult] = useState(null);
  const [validationError, setValidationError] = useState("");

  async function checkCode(e) {
    e.preventDefault();
    setValidationError("");
    setValidationResult(null);
    try {
      const res = await api.validateOffer(testCode, testAmount);
      setValidationResult(res);
    } catch (err) {
      setValidationError(err.message);
    }
  }

  return (
    <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900">Offers &amp; Promo Codes</h1>
          <p className="mt-1 text-sm text-neutral-600">
            Apply any active promo code during checkout to get instant savings.
          </p>
        </div>
        <button type="button" className="btn-secondary" onClick={onBack}>
          Back to Events
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {offers.map((offer) => (
          <div key={offer.id} className="flex flex-col justify-between rounded-lg border border-neutral-200 bg-white p-5">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="rounded bg-rose-50 px-2.5 py-1 font-mono text-xs font-bold text-[#d63352]">
                  {offer.code}
                </span>
                <span className="text-xs font-medium text-neutral-500">
                  Min order {formatINR(offer.min_amount)}
                </span>
              </div>
              <h2 className="mt-3 text-base font-bold text-neutral-900">{offer.title}</h2>
              <p className="mt-1 text-xs leading-relaxed text-neutral-600">{offer.description}</p>
            </div>
            <div className="mt-4 flex items-center gap-2 border-t border-neutral-100 pt-3">
              <button
                type="button"
                className="btn-secondary flex-1 !text-xs"
                onClick={() => {
                  navigator.clipboard?.writeText(offer.code).catch(() => {});
                  setCopiedCode(offer.code);
                  onUseCode?.(offer.code);
                }}
              >
                {copiedCode === offer.code ? "Copied" : "Copy Code"}
              </button>
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={checkCode} className="mt-8 rounded-lg border border-neutral-200 bg-white p-5">
        <h3 className="text-sm font-bold text-neutral-900">Check Offer Eligibility</h3>
        <div className="mt-3 flex flex-wrap items-end gap-3">
          <label className="field-label flex-1 min-w-[180px]">
            Offer Code
            <input
              className="field-input uppercase"
              value={testCode}
              onChange={(e) => setTestCode(e.target.value)}
              placeholder="e.g. CRED100"
              required
            />
          </label>
          <label className="field-label w-40">
            Order Amount (INR)
            <input
              type="number"
              min="1"
              className="field-input"
              value={testAmount}
              onChange={(e) => setTestAmount(e.target.value)}
              required
            />
          </label>
          <button type="submit" className="btn-brand">
            Check Discount
          </button>
        </div>
        {validationError && (
          <p className="mt-3 text-xs font-medium text-rose-600" role="alert">
            {validationError}
          </p>
        )}
        {validationResult && (
          <p className="mt-3 text-xs font-medium text-emerald-700" role="status">
            Valid offer: save {formatINR(validationResult.discount_amount)} (Final payable:{" "}
            {formatINR(validationResult.final_amount)}).
          </p>
        )}
      </form>
    </section>
  );
}

export function GiftCardsView({
  user,
  giftCards,
  onPurchased,
  onOpenAuth,
  onBack,
}) {
  const [amount, setAmount] = useState("1000");
  const [recipientEmail, setRecipientEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const [lookupCode, setLookupCode] = useState("");
  const [lookupCard, setLookupCard] = useState(null);
  const [lookupError, setLookupError] = useState("");

  async function handleBuy(e) {
    e.preventDefault();
    if (!user) {
      onOpenAuth();
      return;
    }
    setBusy(true);
    setMessage("");
    setError("");
    try {
      const card = await api.purchaseGiftCard({
        amount,
        recipient_email: recipientEmail,
      });
      setMessage(`Gift card ${card.code} issued with balance ${formatINR(card.balance)}.`);
      setRecipientEmail("");
      await onPurchased();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleLookup(e) {
    e.preventDefault();
    setLookupError("");
    setLookupCard(null);
    try {
      const card = await api.validateGiftCard(lookupCode);
      setLookupCard(card);
    } catch (err) {
      setLookupError(err.message);
    }
  }

  return (
    <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900">Gift Cards</h1>
          <p className="mt-1 text-sm text-neutral-600">
            Buy digital gift cards or check remaining balance on an existing code.
          </p>
        </div>
        <button type="button" className="btn-secondary" onClick={onBack}>
          Back to Events
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleBuy} className="rounded-lg border border-neutral-200 bg-white p-5">
          <h2 className="text-base font-bold text-neutral-900">Purchase a Gift Card</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {["500", "1000", "2000", "5000"].map((preset) => (
              <button
                key={preset}
                type="button"
                onClick={() => setAmount(preset)}
                className={`rounded border px-3 py-1.5 text-xs font-semibold ${
                  amount === preset
                    ? "border-[#f84464] bg-rose-50 text-[#d63352]"
                    : "border-neutral-300 text-neutral-700 hover:bg-neutral-50"
                }`}
              >
                {formatINR(preset)}
              </button>
            ))}
          </div>
          <div className="mt-4 space-y-3">
            <label className="field-label">
              Amount (INR)
              <input
                type="number"
                min="100"
                max="50000"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                className="field-input"
                required
              />
            </label>
            <label className="field-label">
              Recipient Email (optional)
              <input
                type="email"
                value={recipientEmail}
                onChange={(e) => setRecipientEmail(e.target.value)}
                placeholder="friend@example.com"
                className="field-input"
              />
            </label>
          </div>
          {message && <p className="mt-3 text-xs font-medium text-emerald-700">{message}</p>}
          {error && <p className="mt-3 text-xs font-medium text-rose-600">{error}</p>}
          <button type="submit" disabled={busy} className="btn-brand mt-4 w-full">
            {busy ? "Issuing..." : user ? "Buy Gift Card" : "Sign in to Buy Gift Card"}
          </button>
        </form>

        <div className="space-y-6">
          <form onSubmit={handleLookup} className="rounded-lg border border-neutral-200 bg-white p-5">
            <h2 className="text-base font-bold text-neutral-900">Check Gift Card Balance</h2>
            <div className="mt-3 flex gap-2">
              <input
                value={lookupCode}
                onChange={(e) => setLookupCode(e.target.value)}
                placeholder="Enter gift card code (e.g. GIFT-ABCD-1234)"
                className="field-input !mt-0 flex-1 uppercase"
                required
              />
              <button type="submit" className="btn-secondary">
                Check
              </button>
            </div>
            {lookupError && <p className="mt-2 text-xs font-medium text-rose-600">{lookupError}</p>}
            {lookupCard && (
              <p className="mt-2 text-xs font-medium text-emerald-700">
                Code {lookupCard.code} is active. Remaining balance: {formatINR(lookupCard.balance)}.
              </p>
            )}
          </form>

          {user && (
            <div className="rounded-lg border border-neutral-200 bg-white p-5">
              <h2 className="text-base font-bold text-neutral-900">Your Gift Cards</h2>
              {giftCards.length ? (
                <ul className="mt-3 space-y-2">
                  {giftCards.map((card) => (
                    <li
                      key={card.id}
                      className="flex items-center justify-between rounded border border-neutral-200 px-3 py-2 text-xs"
                    >
                      <span className="font-mono font-bold text-neutral-800">{card.code}</span>
                      <span className="font-semibold text-neutral-700">
                        Balance: {formatINR(card.balance)}
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-xs text-neutral-500">You have not purchased any gift cards yet.</p>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
