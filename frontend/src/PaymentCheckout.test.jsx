import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";
import { api, getAccessToken } from "./api.js";

vi.mock("./api.js", () => ({
  getAccessToken: vi.fn(() => "fake-jwt"),
  clearTokens: vi.fn(),
  api: {
    listEvents: vi.fn(),
    getProfile: vi.fn(),
    listBookings: vi.fn(),
    listOffers: vi.fn(),
    validateOffer: vi.fn(),
    listGiftCards: vi.fn(),
    purchaseGiftCard: vi.fn(),
    validateGiftCard: vi.fn(),
    createEvent: vi.fn(),
    updateEvent: vi.fn(),
    deleteEvent: vi.fn(),
    addSeats: vi.fn(),
    createBooking: vi.fn(),
    cancelBooking: vi.fn(),
    createPaymentOrder: vi.fn(),
    verifyPayment: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
  },
}));

const futureDate = new Date(Date.now() + 86400000 * 5).toISOString();

describe("Payment Gateway Checkout Flow", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    getAccessToken.mockReturnValue("fake-jwt");
    api.listEvents.mockResolvedValue([
      {
        id: 21,
        title: "Delhi Theatre Fest",
        description: "Evening drama",
        event_code: "DEL21",
        venue: "Kamani Auditorium",
        city: "Delhi",
        category: "Plays",
        start_time: futureDate,
        ticket_price: "500.00",
        total_seats: 100,
        available_seats: 40,
      },
    ]);
    api.listOffers.mockResolvedValue([]);
    api.listGiftCards.mockResolvedValue([]);
    api.listBookings.mockResolvedValue([]);
    api.getProfile.mockResolvedValue({ username: "sania", is_staff: false });
  });

  it("opens Payment Checkout on Book, applies promo code, and verifies UPI payment", async () => {
    const user = userEvent.setup();
    api.createPaymentOrder
      .mockResolvedValueOnce({
        order_id: "order_abc1",
        gross_amount: "500.00",
        offer_discount: "0.00",
        gift_card_amount: "0.00",
        payable_amount: "500.00",
      })
      .mockResolvedValueOnce({
        order_id: "order_abc2",
        gross_amount: "500.00",
        offer_discount: "100.00",
        gift_card_amount: "0.00",
        payable_amount: "400.00",
      });

    api.verifyPayment.mockResolvedValue({
      payment: {
        order_id: "order_abc2",
        payment_id: "pay_999",
        status: "paid",
      },
      booking: {
        id: 88,
        event: 21,
        status: "confirmed",
      },
    });

    render(<App />);
    await waitFor(() => expect(screen.getByRole("button", { name: "Book" })).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "Book" }));

    await waitFor(() => {
      expect(api.createPaymentOrder).toHaveBeenCalledWith({
        event_id: 21,
        quantity: 1,
        offer_code: "",
        gift_card_code: "",
      });
    });

    expect(screen.getByRole("dialog", { name: /checkout/i })).toBeInTheDocument();

    await user.type(screen.getByLabelText(/promo code/i), "CRED100");
    await user.click(screen.getByRole("button", { name: /apply/i }));

    await waitFor(() => {
      expect(api.createPaymentOrder).toHaveBeenLastCalledWith({
        event_id: 21,
        quantity: 1,
        offer_code: "CRED100",
        gift_card_code: "",
      });
    });

    await user.type(screen.getByLabelText(/upi id/i), "sania@okicici");
    await user.click(screen.getByRole("button", { name: /pay ₹400/i }));

    await waitFor(() => {
      expect(api.verifyPayment).toHaveBeenCalledWith({
        order_id: "order_abc2",
        method: "upi",
        payment_details: { upi_id: "sania@okicici" },
      });
    });

    await waitFor(() => {
      expect(screen.queryByRole("dialog", { name: /checkout/i })).not.toBeInTheDocument();
    });
    expect(screen.getByRole("status")).toHaveTextContent(/pay_999/i);
  });

  it("shows gateway error message inside checkout modal when payment fails", async () => {
    const user = userEvent.setup();
    api.createPaymentOrder.mockResolvedValue({
      order_id: "order_fail1",
      gross_amount: "500.00",
      offer_discount: "0.00",
      gift_card_amount: "0.00",
      payable_amount: "500.00",
    });
    api.verifyPayment.mockRejectedValue(new Error("UPI transaction declined by bank."));

    render(<App />);
    await waitFor(() => expect(screen.getByRole("button", { name: "Book" })).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "Book" }));
    await waitFor(() => expect(screen.getByRole("dialog", { name: /checkout/i })).toBeInTheDocument());

    await user.type(screen.getByLabelText(/upi id/i), "fail@upi");
    await user.click(screen.getByRole("button", { name: /pay ₹500/i }));

    await waitFor(() => {
      expect(screen.getByText(/upi transaction declined by bank/i)).toBeInTheDocument();
    });
    expect(screen.getByRole("dialog", { name: /checkout/i })).toBeInTheDocument();
  });

  it("enforces strictly integer card expiry month/year and ignores non-digit strings", async () => {
    const user = userEvent.setup();
    api.createPaymentOrder.mockResolvedValue({
      order_id: "order_card1",
      gross_amount: "500.00",
      offer_discount: "0.00",
      gift_card_amount: "0.00",
      payable_amount: "500.00",
    });
    api.verifyPayment.mockResolvedValue({
      payment: { order_id: "order_card1", payment_id: "pay_card1", status: "paid" },
      booking: { id: 90, event: 21, status: "confirmed" },
    });

    render(<App />);
    await waitFor(() => expect(screen.getByRole("button", { name: "Book" })).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "Book" }));
    await waitFor(() => expect(screen.getByRole("dialog", { name: /checkout/i })).toBeInTheDocument());

    await user.click(screen.getByRole("tab", { name: "Card" }));

    const cardInput = screen.getByLabelText(/card number/i);
    const monthInput = screen.getByLabelText(/expiry month/i);
    const yearInput = screen.getByLabelText(/expiry year/i);
    const cvvInput = screen.getByLabelText(/cvv/i);

    await user.type(monthInput, "DEEEP");
    expect(monthInput.value).toBe("");

    await user.type(cardInput, "4111111111114242");
    await user.type(monthInput, "12");
    await user.type(yearInput, "2028");
    await user.type(cvvInput, "123");

    await user.click(screen.getByRole("button", { name: /pay ₹500/i }));

    await waitFor(() => {
      expect(api.verifyPayment).toHaveBeenCalledWith({
        order_id: "order_card1",
        method: "card",
        payment_details: {
          card_last4: "4242",
          expiry_month: 12,
          expiry_year: 2028,
          card_cvv: 123,
        },
      });
    });
  });
});
