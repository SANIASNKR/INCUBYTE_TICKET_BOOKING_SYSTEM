import { useEffect, useState } from "react";
import { api } from "../api.js";
import { formatEventDate, formatINR } from "../constants.js";

const BANKS = ["HDFC Bank", "ICICI Bank", "State Bank of India", "Axis Bank", "Kotak Mahindra Bank"];

export function PaymentCheckoutModal({ event, quantity, onSuccess, onClose }) {
  const [order, setOrder] = useState(null);
  const [offerCode, setOfferCode] = useState("");
  const [giftCardCode, setGiftCardCode] = useState("");
  const [method, setMethod] = useState("upi");
  const [upiId, setUpiId] = useState("");
  const [cardNumber, setCardNumber] = useState("");
  const [expiryMonth, setExpiryMonth] = useState("");
  const [expiryYear, setExpiryYear] = useState("");
  const [cardCvv, setCardCvv] = useState("");
  const [bank, setBank] = useState(BANKS[0]);

  const [loadingOrder, setLoadingOrder] = useState(true);
  const [paying, setPaying] = useState(false);
  const [error, setError] = useState("");

  async function fetchOrder(nextOffer = offerCode, nextGiftCard = giftCardCode) {
    setLoadingOrder(true);
    setError("");
    try {
      const created = await api.createPaymentOrder({
        event_id: event.id,
        quantity,
        offer_code: nextOffer.trim(),
        gift_card_code: nextGiftCard.trim(),
      });
      setOrder(created);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingOrder(false);
    }
  }

  useEffect(() => {
    fetchOrder("", "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [event.id, quantity]);

  async function handleApplyDiscounts(e) {
    e.preventDefault();
    await fetchOrder(offerCode, giftCardCode);
  }

  async function handlePay(e) {
    e.preventDefault();
    if (!order) return;
    setPaying(true);
    setError("");

    const payableNum = Number(order.payable_amount || 0);
    let selectedMethod = method;
    let paymentDetails = {};

    if (payableNum <= 0) {
      selectedMethod = "gift_card";
    } else if (method === "upi") {
      paymentDetails = { upi_id: upiId.trim() };
    } else if (method === "card") {
      const digits = cardNumber.replace(/\D/g, "");
      const monthInt = parseInt(expiryMonth, 10);
      const yearInt = parseInt(expiryYear, 10);
      const cvvInt = parseInt(cardCvv, 10);
      if (!Number.isInteger(monthInt) || !Number.isInteger(yearInt)) {
        setError("Expiry month and year must be valid integers.");
        setPaying(false);
        return;
      }
      if (!Number.isInteger(cvvInt)) {
        setError("CVV must be an integer.");
        setPaying(false);
        return;
      }
      paymentDetails = {
        card_last4: digits.slice(-4),
        expiry_month: monthInt,
        expiry_year: yearInt,
        card_cvv: cvvInt,
      };
    } else if (method === "netbanking") {
      paymentDetails = { bank };
    }

    try {
      const result = await api.verifyPayment({
        order_id: order.order_id,
        method: selectedMethod,
        payment_details: paymentDetails,
      });
      await onSuccess(result);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setPaying(false);
    }
  }

  const payable = Number(order?.payable_amount ?? event.ticket_price * quantity);

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-black/55 p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-label="Payment Checkout"
        className="my-6 w-full max-w-lg rounded-lg bg-white p-6 shadow-xl"
      >
        <div className="flex items-start justify-between border-b border-neutral-200 pb-3">
          <div>
            <h2 className="text-lg font-bold text-neutral-900">Payment Checkout</h2>
            <p className="mt-0.5 text-xs text-neutral-500">
              {event.title} · {quantity} {quantity === 1 ? "ticket" : "tickets"}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close checkout"
            className="rounded p-1 text-neutral-500 hover:bg-neutral-100"
          >
            ✕
          </button>
        </div>

        <div className="mt-4 rounded-md border border-neutral-200 bg-neutral-50 p-3.5 text-xs text-neutral-700">
          <p className="font-semibold text-neutral-900">
            {event.venue}
            {event.city ? `, ${event.city}` : ""}
          </p>
          <p className="mt-0.5 text-neutral-500">{formatEventDate(event.start_time)}</p>
        </div>

        <form onSubmit={handleApplyDiscounts} className="mt-4 grid gap-2.5 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
          <label className="field-label">
            Promo Code
            <input
              type="text"
              value={offerCode}
              onChange={(e) => setOfferCode(e.target.value)}
              placeholder="e.g. CRED100"
              className="field-input uppercase"
            />
          </label>
          <label className="field-label">
            Gift Card Code
            <input
              type="text"
              value={giftCardCode}
              onChange={(e) => setGiftCardCode(e.target.value)}
              placeholder="GIFT-XXXX-XXXX"
              className="field-input uppercase"
            />
          </label>
          <button
            type="submit"
            disabled={loadingOrder}
            className="btn-secondary h-[38px]"
          >
            Apply
          </button>
        </form>

        {order && (
          <div className="mt-4 space-y-1.5 border-y border-neutral-200 py-3 text-xs">
            <div className="flex justify-between text-neutral-600">
              <span>Ticket Subtotal ({quantity} × {formatINR(event.ticket_price)})</span>
              <span>{formatINR(order.gross_amount)}</span>
            </div>
            {Number(order.offer_discount) > 0 && (
              <div className="flex justify-between text-emerald-700">
                <span>Promo Discount ({order.offer_code})</span>
                <span>−{formatINR(order.offer_discount)}</span>
              </div>
            )}
            {Number(order.gift_card_amount) > 0 && (
              <div className="flex justify-between text-emerald-700">
                <span>Gift Card Applied ({order.gift_card_code})</span>
                <span>−{formatINR(order.gift_card_amount)}</span>
              </div>
            )}
            <div className="flex justify-between pt-1.5 text-sm font-bold text-neutral-900">
              <span>Payable Amount</span>
              <span>{formatINR(order.payable_amount)}</span>
            </div>
          </div>
        )}

        {error && (
          <div role="alert" className="mt-4 rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handlePay} className="mt-4 space-y-4">
          {payable > 0 && (
            <>
              <div className="grid grid-cols-3 gap-2" role="tablist" aria-label="Payment method">
                {[
                  { id: "upi", label: "UPI" },
                  { id: "card", label: "Card" },
                  { id: "netbanking", label: "NetBanking" },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    aria-selected={method === tab.id}
                    onClick={() => setMethod(tab.id)}
                    className={`rounded-md border py-2 text-xs font-semibold transition ${
                      method === tab.id
                        ? "border-[#f84464] bg-rose-50 text-[#d63352]"
                        : "border-neutral-300 bg-white text-neutral-700 hover:bg-neutral-50"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              {method === "upi" && (
                <label className="field-label">
                  UPI ID
                  <input
                    type="text"
                    value={upiId}
                    onChange={(e) => setUpiId(e.target.value)}
                    placeholder="username@okicici"
                    className="field-input"
                    required
                  />
                </label>
              )}

              {method === "card" && (
                <div className="grid gap-3 sm:grid-cols-3">
                  <label className="field-label sm:col-span-3">
                    Card Number
                    <input
                      type="text"
                      inputMode="numeric"
                      pattern="[0-9]*"
                      maxLength="16"
                      value={cardNumber}
                      onChange={(e) => setCardNumber(e.target.value.replace(/\D/g, "").slice(0, 16))}
                      placeholder="4111111111114242"
                      className="field-input"
                      required
                    />
                  </label>
                  <label className="field-label">
                    Expiry Month (MM)
                    <input
                      type="text"
                      inputMode="numeric"
                      pattern="[0-9]*"
                      maxLength="2"
                      value={expiryMonth}
                      onChange={(e) => setExpiryMonth(e.target.value.replace(/\D/g, "").slice(0, 2))}
                      placeholder="12"
                      className="field-input"
                      required
                    />
                  </label>
                  <label className="field-label">
                    Expiry Year (YYYY)
                    <input
                      type="text"
                      inputMode="numeric"
                      pattern="[0-9]*"
                      maxLength="4"
                      value={expiryYear}
                      onChange={(e) => setExpiryYear(e.target.value.replace(/\D/g, "").slice(0, 4))}
                      placeholder="2028"
                      className="field-input"
                      required
                    />
                  </label>
                  <label className="field-label">
                    CVV
                    <input
                      type="password"
                      inputMode="numeric"
                      pattern="[0-9]*"
                      maxLength="4"
                      value={cardCvv}
                      onChange={(e) => setCardCvv(e.target.value.replace(/\D/g, "").slice(0, 4))}
                      placeholder="123"
                      className="field-input"
                      required
                    />
                  </label>
                </div>
              )}

              {method === "netbanking" && (
                <label className="field-label">
                  Select Bank
                  <select
                    value={bank}
                    onChange={(e) => setBank(e.target.value)}
                    className="field-input"
                  >
                    {BANKS.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </>
          )}

          <div className="flex items-center justify-end gap-2 pt-2">
            <button type="button" className="btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button
              type="submit"
              disabled={loadingOrder || paying || !order}
              className="btn-brand"
            >
              {paying ? "Processing..." : `Pay ${formatINR(payable)}`}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
