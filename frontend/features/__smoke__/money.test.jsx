import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Money from "@/components/common/Money";

describe("Money", () => {
  it("formats INR with Indian grouping", () => {
    render(<Money value={125000} />);
    // en-IN grouping: ₹1,25,000.00
    expect(screen.getByText(/1,25,000/)).toBeInTheDocument();
  });
});
