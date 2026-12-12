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

const futureDate = new Date(Date.now() + 86400000 * 4).toISOString();

describe("Offers, Gift Cards, Bookings & Admin Seat Management", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    getAccessToken.mockReturnValue("fake-jwt");
    api.listEvents.mockResolvedValue([
      {
        id: 10,
        title: "Pune Comedy Gala",
        description: "Stand-up special",
        event_code: "PUN10",
        venue: "Bal Gandharva",
        city: "Pune",
        category: "Shows",
        start_time: futureDate,
        ticket_price: "500.00",
        total_seats: 100,
        available_seats: 60,
      },
    ]);
    api.listOffers.mockResolvedValue([
      {
        id: 1,
        code: "CRED100",
        title: "CRED Pay Instant Cashback",
        description: "Flat ₹100 off on ticket orders of ₹500 or more.",
        discount_type: "flat",
        discount_value: "100.00",
        min_amount: "500.00",
      },
    ]);
    api.listGiftCards.mockResolvedValue([]);
    api.listBookings.mockResolvedValue([
      {
        id: 55,
        event: 10,
        event_title: "Pune Comedy Gala",
        event_city: "Pune",
        event_category: "Shows",
        event_start_time: futureDate,
        quantity: 2,
        price_at_booking: "500.00",
        total_price: "1000.00",
        status: "confirmed",
        created_at: new Date().toISOString(),
      },
    ]);
    api.getProfile.mockResolvedValue({ username: "sania", is_staff: false });
  });

  it("navigates to Offers view and validates a promo code", async () => {
    const user = userEvent.setup();
    api.validateOffer.mockResolvedValue({
      discount_amount: "100.00",
      final_amount: "900.00",
    });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Pune Comedy Gala")).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "Offers" }));
    expect(screen.getByText("CRED100")).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText(/e\.g\. cred100/i), "CRED100");
    await user.click(screen.getByRole("button", { name: /check discount/i }));

    await waitFor(() => {
      expect(api.validateOffer).toHaveBeenCalledWith("CRED100", "1000");
    });
    expect(screen.getByText(/valid offer: save/i)).toBeInTheDocument();
  });

  it("navigates to Gift Cards view, buys a gift card, and checks balance", async () => {
    const user = userEvent.setup();
    api.purchaseGiftCard.mockResolvedValue({
      id: 7,
      code: "GIFT-9988-AABB",
      initial_balance: "1000.00",
      balance: "1000.00",
    });
    api.validateGiftCard.mockResolvedValue({
      id: 7,
      code: "GIFT-9988-AABB",
      balance: "1000.00",
    });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Pune Comedy Gala")).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "Gift Cards" }));
    await user.click(screen.getByRole("button", { name: /buy gift card/i }));

    await waitFor(() => {
      expect(api.purchaseGiftCard).toHaveBeenCalledWith({
        amount: "1000",
        recipient_email: "",
      });
    });
    expect(screen.getByText(/GIFT-9988-AABB issued/i)).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText(/enter gift card code/i), "GIFT-9988-AABB");
    await user.click(screen.getByRole("button", { name: "Check" }));

    await waitFor(() => {
      expect(api.validateGiftCard).toHaveBeenCalledWith("GIFT-9988-AABB");
    });
    expect(screen.getByText(/is active\. remaining balance:/i)).toBeInTheDocument();
  });

  it("allows staff users to add seats via the Add Seats modal", async () => {
    const user = userEvent.setup();
    api.getProfile.mockResolvedValue({ username: "admin", is_staff: true });
    api.addSeats.mockResolvedValue({ id: 10, total_seats: 150, available_seats: 110 });

    render(<App />);
    await waitFor(() => expect(screen.getByRole("button", { name: "+ Seats" })).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "+ Seats" }));
    const seatsInput = screen.getByLabelText(/seats to add/i);
    await user.clear(seatsInput);
    await user.type(seatsInput, "50");
    await user.click(screen.getByRole("button", { name: "Add Seats" }));

    await waitFor(() => {
      expect(api.addSeats).toHaveBeenCalledWith(10, 50);
    });
  });

  it("shows My Bookings with confirmed status and cancels a booking", async () => {
    const user = userEvent.setup();
    api.cancelBooking.mockResolvedValue({ id: 55, status: "cancelled" });

    render(<App />);
    await waitFor(() => expect(screen.getByRole("button", { name: "My Bookings" })).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: "My Bookings" }));
    expect(screen.getByText("confirmed")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => {
      expect(api.cancelBooking).toHaveBeenCalledWith(55);
    });
  });
});
