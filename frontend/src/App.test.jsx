import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";
import { api, getAccessToken } from "./api.js";

vi.mock("./api.js", () => ({
  getAccessToken: vi.fn(() => null),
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

const sampleEvents = [
  {
    id: 1,
    title: "Mr. & Mrs. Grey",
    description: "Mystery thriller in theatres.",
    event_code: "MOV101",
    venue: "PVR Elante",
    city: "Chandigarh",
    category: "Movies",
    start_time: new Date(Date.now() + 86400000 * 3).toISOString(),
    ticket_price: "320.00",
    total_seats: 120,
    available_seats: 45,
  },
  {
    id: 2,
    title: "Prateek Kuhad Live",
    description: "Acoustic tour night.",
    event_code: "SHW202",
    venue: "NCPA",
    city: "Mumbai",
    category: "Shows",
    start_time: new Date(Date.now() + 86400000 * 5).toISOString(),
    ticket_price: "999.00",
    total_seats: 300,
    available_seats: 0,
  },
];

describe("Event Booking App - Layout, Navigation, Location & Carousel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.listEvents.mockResolvedValue(sampleEvents);
    api.listOffers.mockResolvedValue([
      {
        id: 1,
        code: "CRED100",
        title: "CRED Pay Cashback",
        description: "Get ₹100 off on orders above ₹500",
        discount_type: "flat",
        discount_value: "100.00",
        min_amount: "500.00",
      },
    ]);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("renders header with search bar, 5 city options, and Sign in button", async () => {
    render(<App />);
    await waitFor(() => expect(api.listEvents).toHaveBeenCalled());

    expect(
      screen.getByPlaceholderText(/search for shows, movies, plays, sports/i)
    ).toBeInTheDocument();

    const citySelect = screen.getByLabelText(/select location/i);
    const optionTexts = within(citySelect)
      .getAllByRole("option")
      .map((opt) => opt.textContent);

    expect(optionTexts).toEqual(
      expect.arrayContaining([
        "Ahmedabad",
        "Pune",
        "Chandigarh",
        "Delhi",
        "Mumbai",
      ])
    );
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });

  it("renders Shows, Movies, Plays, Sports on the left and only Offers and Gift Cards on the right", async () => {
    render(<App />);
    await waitFor(() => expect(api.listEvents).toHaveBeenCalled());

    const leftNav = screen.getByTestId("category-nav");
    const rightNav = screen.getByTestId("utility-nav");

    for (const label of ["Shows", "Movies", "Plays", "Sports"]) {
      expect(within(leftNav).getByRole("button", { name: label })).toBeInTheDocument();
    }

    expect(within(rightNav).getByRole("button", { name: "Offers" })).toBeInTheDocument();
    expect(within(rightNav).getByRole("button", { name: "Gift Cards" })).toBeInTheDocument();
    expect(within(rightNav).queryByText(/listyourshow/i)).not.toBeInTheDocument();
    expect(within(rightNav).queryByText(/corporates/i)).not.toBeInTheDocument();
  });

  it("filters events when clicking category tabs and changing location", async () => {
    const user = userEvent.setup();
    render(<App />);
    await waitFor(() => expect(api.listEvents).toHaveBeenCalled());

    await user.click(screen.getByRole("button", { name: "Movies" }));
    await waitFor(() => {
      expect(api.listEvents).toHaveBeenLastCalledWith(
        expect.objectContaining({ category: "Movies" })
      );
    });

    await user.selectOptions(screen.getByLabelText(/select location/i), "Mumbai");
    await waitFor(() => {
      expect(api.listEvents).toHaveBeenLastCalledWith(
        expect.objectContaining({ category: "Movies", city: "Mumbai" })
      );
    });
  });

  it("supports moving carousel navigation via buttons and auto-advance", async () => {
    vi.useFakeTimers();
    render(<App />);
    await act(async () => {
      await Promise.resolve();
    });

    const carousel = screen.getByRole("region", { name: /featured promotions/i });
    expect(carousel).toHaveAttribute("data-active-slide", "0");

    fireEvent.click(screen.getByRole("button", { name: /next slide/i }));
    expect(carousel).toHaveAttribute("data-active-slide", "1");

    fireEvent.click(screen.getByRole("button", { name: /previous slide/i }));
    expect(carousel).toHaveAttribute("data-active-slide", "0");

    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(carousel).toHaveAttribute("data-active-slide", "1");
  });

  it("disables booking button for sold-out events and forwards date/price filters", async () => {
    const user = userEvent.setup();
    render(<App />);
    await waitFor(() => expect(screen.getByText("Mr. & Mrs. Grey")).toBeInTheDocument());

    const soldOutBtn = screen.getByRole("button", { name: /sold out/i });
    expect(soldOutBtn).toBeDisabled();

    const minPriceInput = screen.getByLabelText(/min price/i);
    await user.type(minPriceInput, "200");
    await waitFor(() => {
      expect(api.listEvents).toHaveBeenLastCalledWith(
        expect.objectContaining({ min_price: "200" })
      );
    });
  });

  it("recovers gracefully on startup when an expired token causes getProfile to reject", async () => {
    getAccessToken.mockReturnValueOnce("stale-jwt");
    api.getProfile.mockRejectedValueOnce(new Error("Given token not valid for any token type"));

    render(<App />);
    await waitFor(() => expect(screen.getByText("Mr. & Mrs. Grey")).toBeInTheDocument());

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });
});
